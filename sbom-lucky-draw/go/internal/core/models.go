package core

import (
	"time"

	"gorm.io/gorm"
)

type User struct {
	ID             uint           `gorm:"primaryKey" json:"id"`
	Email          string         `gorm:"uniqueIndex;size:255" json:"email"`
	Username       string         `gorm:"uniqueIndex;size:100" json:"username"`
	HashedPassword string         `json:"-"`
	IsAdmin        bool           `gorm:"default:false" json:"is_admin"`
	IsActive       bool           `gorm:"default:true" json:"is_active"`
	CreatedAt      time.Time      `json:"created_at"`
	UpdatedAt      time.Time      `json:"-"`
	DeletedAt      gorm.DeletedAt `gorm:"index" json:"-"`
}

type Prize struct {
	ID          uint      `gorm:"primaryKey" json:"id"`
	Name        string    `gorm:"size:200" json:"name"`
	Description string    `json:"description"`
	Value       float64   `json:"value"`
	Quantity    int       `gorm:"default:1" json:"quantity"`
	IsActive    bool      `gorm:"default:true" json:"is_active"`
	CreatedAt   time.Time `json:"created_at"`
}

type Draw struct {
	ID         uint       `gorm:"primaryKey" json:"id"`
	Title      string     `gorm:"size:200" json:"title"`
	Description string    `json:"description"`
	PrizeID    uint       `json:"prize_id"`
	Status     string     `gorm:"default:open;size:50" json:"status"`
	WinnerID   *uint      `json:"winner_id"`
	DrawnAt    *time.Time `json:"drawn_at"`
	CreatedAt  time.Time  `json:"created_at"`
	MaxEntries int        `gorm:"default:100" json:"max_entries"`

	Prize  Prize `gorm:"foreignKey:PrizeID" json:"prize,omitempty"`
	Winner *User `gorm:"foreignKey:WinnerID" json:"winner,omitempty"`
}

type DrawEntry struct {
	ID        uint      `gorm:"primaryKey" json:"id"`
	DrawID    uint      `json:"draw_id"`
	UserID    uint      `json:"user_id"`
	EnteredAt time.Time `json:"entered_at"`

	Draw Draw `gorm:"foreignKey:DrawID" json:"-"`
	User User `gorm:"foreignKey:UserID" json:"-"`
}
