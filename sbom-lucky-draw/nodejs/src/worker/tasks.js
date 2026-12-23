/**
 * Background worker tasks (Node.js).
 * Demonstrates multi-module for SBOM aggregation.
 */

const cron = require('node-cron');
const { PrismaClient } = require('@prisma/client');

const prisma = new PrismaClient();

async function cleanupOldDraws() {
  const cutoff = new Date();
  cutoff.setDate(cutoff.getDate() - 30);
  const result = await prisma.draw.updateMany({
    where: {
      status: 'open',
      createdAt: { lt: cutoff },
    },
    data: { status: 'closed' },
  });
  console.log(`Closed ${result.count} old draws`);
  return result.count;
}

function scheduleCleanup() {
  // Run daily at 3 AM
  cron.schedule('0 3 * * *', () => {
    cleanupOldDraws().catch(console.error);
  });
}

module.exports = {
  cleanupOldDraws,
  scheduleCleanup,
};
