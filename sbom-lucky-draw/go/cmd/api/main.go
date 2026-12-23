package main

import (
	"log"
	"math/rand"
	"net/http"
	"os"
	"strconv"
	"time"

	"github.com/gin-contrib/cors"
	"github.com/gin-gonic/gin"
	"github.com/example/lucky-draw/internal/core"
	"gorm.io/driver/postgres"
	"gorm.io/gorm"
)

func main() {
	dsn := os.Getenv("DATABASE_URL")
	if dsn == "" {
		dsn = "host=localhost user=lucky password=lucky dbname=lucky_draw port=5432 sslmode=disable"
	}

	db, err := gorm.Open(postgres.Open(dsn), &gorm.Config{})
	if err != nil {
		log.Fatal("failed to connect database:", err)
	}

	// Auto migrate
	if err := db.AutoMigrate(&core.User{}, &core.Prize{}, &core.Draw{}, &core.DrawEntry{}); err != nil {
		log.Fatal(err)
	}

	// Seed admin
	var count int64
	db.Model(&core.User{}).Where("username = ?", "admin").Count(&count)
	if count == 0 {
		hash, _ := core.HashPassword("admin123")
		db.Create(&core.User{
			Email:          "admin@lucky.draw",
			Username:       "admin",
			HashedPassword: hash,
			IsAdmin:        true,
		})
		log.Println("Seeded admin user")
	}

	r := gin.Default()
	r.Use(cors.Default())

	// Auth middleware
	authMW := func(c *gin.Context) {
		h := c.GetHeader("Authorization")
		if len(h) < 8 || h[:7] != "Bearer " {
			c.AbortWithStatusJSON(http.StatusUnauthorized, gin.H{"error": "missing token"})
			return
		}
		claims, err := core.ParseToken(h[7:])
		if err != nil {
			c.AbortWithStatusJSON(http.StatusUnauthorized, gin.H{"error": "invalid token"})
			return
		}
		c.Set("claims", claims)
		c.Next()
	}

	adminMW := func(c *gin.Context) {
		claims := c.MustGet("claims").(*core.Claims)
		if !claims.IsAdmin {
			c.AbortWithStatusJSON(http.StatusForbidden, gin.H{"error": "admin required"})
			return
		}
		c.Next()
	}

	// ---------- Auth ----------
	r.POST("/auth/register", func(c *gin.Context) {
		var body struct {
			Email    string `json:"email" binding:"required,email"`
			Username string `json:"username" binding:"required,min=3"`
			Password string `json:"password" binding:"required,min=6"`
		}
		if err := c.ShouldBindJSON(&body); err != nil {
			c.JSON(http.StatusBadRequest, gin.H{"error": err.Error()})
			return
		}
		hash, err := core.HashPassword(body.Password)
		if err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"error": "hash failed"})
			return
		}
		user := core.User{Email: body.Email, Username: body.Username, HashedPassword: hash}
		if err := db.Create(&user).Error; err != nil {
			c.JSON(http.StatusBadRequest, gin.H{"error": "user exists or invalid"})
			return
		}
		c.JSON(http.StatusCreated, gin.H{
			"id": user.ID, "email": user.Email, "username": user.Username, "is_admin": user.IsAdmin,
		})
	})

	r.POST("/auth/login", func(c *gin.Context) {
		var body struct {
			Username string `json:"username"`
			Password string `json:"password"`
		}
		if err := c.ShouldBindJSON(&body); err != nil {
			c.JSON(http.StatusBadRequest, gin.H{"error": "bad request"})
			return
		}
		var user core.User
		if err := db.Where("username = ?", body.Username).First(&user).Error; err != nil {
			c.JSON(http.StatusUnauthorized, gin.H{"error": "invalid credentials"})
			return
		}
		if !core.CheckPassword(body.Password, user.HashedPassword) {
			c.JSON(http.StatusUnauthorized, gin.H{"error": "invalid credentials"})
			return
		}
		token, err := core.CreateToken(user.ID, user.Username, user.IsAdmin)
		if err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"error": "token failed"})
			return
		}
		c.JSON(http.StatusOK, gin.H{"access_token": token, "token_type": "bearer"})
	})

	r.GET("/auth/me", authMW, func(c *gin.Context) {
		claims := c.MustGet("claims").(*core.Claims)
		var user core.User
		db.First(&user, claims.UserID)
		c.JSON(http.StatusOK, gin.H{
			"id": user.ID, "email": user.Email, "username": user.Username, "is_admin": user.IsAdmin,
		})
	})

	// ---------- Prizes ----------
	r.POST("/prizes", authMW, adminMW, func(c *gin.Context) {
		var prize core.Prize
		if err := c.ShouldBindJSON(&prize); err != nil {
			c.JSON(http.StatusBadRequest, gin.H{"error": err.Error()})
			return
		}
		db.Create(&prize)
		c.JSON(http.StatusCreated, prize)
	})

	r.GET("/prizes", func(c *gin.Context) {
		var prizes []core.Prize
		db.Where("is_active = ?", true).Find(&prizes)
		c.JSON(http.StatusOK, prizes)
	})

	// ---------- Draws ----------
	r.POST("/draws", authMW, adminMW, func(c *gin.Context) {
		var draw core.Draw
		if err := c.ShouldBindJSON(&draw); err != nil {
			c.JSON(http.StatusBadRequest, gin.H{"error": err.Error()})
			return
		}
		db.Create(&draw)
		c.JSON(http.StatusCreated, draw)
	})

	r.GET("/draws", func(c *gin.Context) {
		var draws []core.Draw
		db.Order("created_at desc").Find(&draws)
		c.JSON(http.StatusOK, draws)
	})

	r.GET("/draws/:id", func(c *gin.Context) {
		id, _ := strconv.Atoi(c.Param("id"))
		var draw core.Draw
		if err := db.First(&draw, id).Error; err != nil {
			c.JSON(http.StatusNotFound, gin.H{"error": "not found"})
			return
		}
		c.JSON(http.StatusOK, draw)
	})

	r.POST("/draws/:id/enter", authMW, func(c *gin.Context) {
		id, _ := strconv.Atoi(c.Param("id"))
		claims := c.MustGet("claims").(*core.Claims)
		var draw core.Draw
		if err := db.First(&draw, id).Error; err != nil || draw.Status != "open" {
			c.JSON(http.StatusBadRequest, gin.H{"error": "draw not open"})
			return
		}
		entry := core.DrawEntry{DrawID: uint(id), UserID: claims.UserID, EnteredAt: time.Now()}
		if err := db.Create(&entry).Error; err != nil {
			c.JSON(http.StatusBadRequest, gin.H{"error": "already entered or error"})
			return
		}
		c.JSON(http.StatusCreated, entry)
	})

	r.POST("/draws/:id/draw-winner", authMW, adminMW, func(c *gin.Context) {
		id, _ := strconv.Atoi(c.Param("id"))
		var draw core.Draw
		if err := db.Preload("Prize").First(&draw, id).Error; err != nil || draw.Status != "open" {
			c.JSON(http.StatusBadRequest, gin.H{"error": "cannot draw"})
			return
		}
		var entries []core.DrawEntry
		db.Where("draw_id = ?", id).Find(&entries)
		if len(entries) == 0 {
			c.JSON(http.StatusBadRequest, gin.H{"error": "no entries"})
			return
		}
		winner := entries[rand.Intn(len(entries))]
		now := time.Now()
		draw.WinnerID = &winner.UserID
		draw.Status = "drawn"
		draw.DrawnAt = &now
		db.Save(&draw)

		var user core.User
		db.First(&user, winner.UserID)
		c.JSON(http.StatusOK, gin.H{
			"draw_id":          draw.ID,
			"title":            draw.Title,
			"winner_username":  user.Username,
			"prize_name":       draw.Prize.Name,
			"drawn_at":         draw.DrawnAt,
		})
	})

	r.GET("/admin/history", authMW, adminMW, func(c *gin.Context) {
		var draws []core.Draw
		db.Preload("Winner").Preload("Prize").Where("status = ?", "drawn").Order("drawn_at desc").Find(&draws)
		result := make([]gin.H, 0, len(draws))
		for _, d := range draws {
			username := ""
			if d.Winner != nil {
				username = d.Winner.Username
			}
			result = append(result, gin.H{
				"draw_id":         d.ID,
				"title":           d.Title,
				"winner_username": username,
				"prize_name":      d.Prize.Name,
				"drawn_at":        d.DrawnAt,
			})
		}
		c.JSON(http.StatusOK, result)
	})

	r.GET("/health", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{"status": "ok", "service": "go-lucky-draw"})
	})

	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}
	log.Println("Go Lucky Draw API listening on :" + port)
	r.Run(":" + port)
}
