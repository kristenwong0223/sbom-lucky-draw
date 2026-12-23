package worker

import (
	"log"
	"time"

	"github.com/example/lucky-draw/internal/core"
	"gorm.io/gorm"
)

// CleanupOldDraws closes draws that have been open longer than the given duration.
func CleanupOldDraws(db *gorm.DB, olderThan time.Duration) (int64, error) {
	cutoff := time.Now().Add(-olderThan)
	result := db.Model(&core.Draw{}).
		Where("status = ? AND created_at < ?", "open", cutoff).
		Update("status", "closed")
	if result.Error != nil {
		return 0, result.Error
	}
	log.Printf("Closed %d old draws", result.RowsAffected)
	return result.RowsAffected, nil
}
