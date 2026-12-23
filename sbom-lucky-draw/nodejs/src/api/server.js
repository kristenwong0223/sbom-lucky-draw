/**
 * Express API for Lucky Draw (Node.js version).
 * Multi-module structure for SBOM testing.
 */

require('dotenv').config();
const express = require('express');
const cors = require('cors');
const helmet = require('helmet');
const morgan = require('morgan');
const compression = require('compression');
const rateLimit = require('express-rate-limit');
const { PrismaClient } = require('@prisma/client');

const auth = require('../core/auth');
const worker = require('../worker/tasks');

const app = express();
const prisma = new PrismaClient();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(helmet());
app.use(cors());
app.use(compression());
app.use(morgan('combined'));
app.use(express.json());
app.use(rateLimit({ windowMs: 15 * 60 * 1000, max: 200 }));

// Auth middleware
function authMiddleware(req, res, next) {
  const header = req.headers.authorization;
  if (!header || !header.startsWith('Bearer ')) {
    return res.status(401).json({ error: 'Missing token' });
  }
  try {
    const payload = auth.verifyToken(header.slice(7));
    req.user = payload;
    next();
  } catch (e) {
    return res.status(401).json({ error: 'Invalid token' });
  }
}

function adminMiddleware(req, res, next) {
  if (!req.user || !req.user.isAdmin) {
    return res.status(403).json({ error: 'Admin required' });
  }
  next();
}

// ---------- Auth routes ----------

app.post('/auth/register', async (req, res) => {
  try {
    const { email, username, password } = req.body;
    if (!email || !username || !password) {
      return res.status(400).json({ error: 'Missing fields' });
    }
    const existing = await prisma.user.findFirst({
      where: { OR: [{ email }, { username }] },
    });
    if (existing) {
      return res.status(400).json({ error: 'User already exists' });
    }
    const hashedPassword = await auth.hashPassword(password);
    const user = await prisma.user.create({
      data: { email, username, hashedPassword },
    });
    res.status(201).json(auth.sanitizeUser(user));
  } catch (e) {
    console.error(e);
    res.status(500).json({ error: 'Registration failed' });
  }
});

app.post('/auth/login', async (req, res) => {
  try {
    const { username, password } = req.body;
    const user = await prisma.user.findUnique({ where: { username } });
    if (!user || !(await auth.verifyPassword(password, user.hashedPassword))) {
      return res.status(401).json({ error: 'Invalid credentials' });
    }
    const token = auth.createToken({
      id: user.id,
      username: user.username,
      isAdmin: user.isAdmin,
    });
    res.json({ access_token: token, token_type: 'bearer' });
  } catch (e) {
    res.status(500).json({ error: 'Login failed' });
  }
});

app.get('/auth/me', authMiddleware, async (req, res) => {
  const user = await prisma.user.findUnique({ where: { id: req.user.id } });
  res.json(auth.sanitizeUser(user));
});

// ---------- Prizes ----------

app.post('/prizes', authMiddleware, adminMiddleware, async (req, res) => {
  const prize = await prisma.prize.create({ data: req.body });
  res.status(201).json(prize);
});

app.get('/prizes', async (req, res) => {
  const prizes = await prisma.prize.findMany({ where: { isActive: true } });
  res.json(prizes);
});

// ---------- Draws ----------

app.post('/draws', authMiddleware, adminMiddleware, async (req, res) => {
  const draw = await prisma.draw.create({ data: req.body });
  res.status(201).json(draw);
});

app.get('/draws', async (req, res) => {
  const draws = await prisma.draw.findMany({ orderBy: { createdAt: 'desc' } });
  res.json(draws);
});

app.get('/draws/:id', async (req, res) => {
  const draw = await prisma.draw.findUnique({ where: { id: Number(req.params.id) } });
  if (!draw) return res.status(404).json({ error: 'Not found' });
  res.json(draw);
});

app.post('/draws/:id/enter', authMiddleware, async (req, res) => {
  const drawId = Number(req.params.id);
  const draw = await prisma.draw.findUnique({ where: { id: drawId } });
  if (!draw || draw.status !== 'open') {
    return res.status(400).json({ error: 'Draw not open' });
  }
  try {
    const entry = await prisma.drawEntry.create({
      data: { drawId, userId: req.user.id },
    });
    res.status(201).json(entry);
  } catch (e) {
    res.status(400).json({ error: 'Already entered or full' });
  }
});

app.post('/draws/:id/draw-winner', authMiddleware, adminMiddleware, async (req, res) => {
  const drawId = Number(req.params.id);
  const draw = await prisma.draw.findUnique({
    where: { id: drawId },
    include: { entries: true, prize: true },
  });
  if (!draw || draw.status !== 'open') {
    return res.status(400).json({ error: 'Cannot draw' });
  }
  if (!draw.entries.length) {
    return res.status(400).json({ error: 'No entries' });
  }
  const winnerEntry = draw.entries[Math.floor(Math.random() * draw.entries.length)];
  const updated = await prisma.draw.update({
    where: { id: drawId },
    data: {
      winnerId: winnerEntry.userId,
      status: 'drawn',
      drawnAt: new Date(),
    },
    include: { winner: true, prize: true },
  });
  res.json({
    draw_id: updated.id,
    title: updated.title,
    winner_username: updated.winner?.username,
    prize_name: updated.prize?.name,
    drawn_at: updated.drawnAt,
  });
});

app.get('/admin/history', authMiddleware, adminMiddleware, async (req, res) => {
  const draws = await prisma.draw.findMany({
    where: { status: 'drawn' },
    include: { winner: true, prize: true },
    orderBy: { drawnAt: 'desc' },
  });
  res.json(
    draws.map((d) => ({
      draw_id: d.id,
      title: d.title,
      winner_username: d.winner?.username,
      prize_name: d.prize?.name,
      drawn_at: d.drawnAt,
    }))
  );
});

app.get('/health', (req, res) => {
  res.json({ status: 'ok', service: 'nodejs-lucky-draw' });
});

// Seed admin on start
async function seed() {
  const admin = await prisma.user.findUnique({ where: { username: 'admin' } });
  if (!admin) {
    await prisma.user.create({
      data: {
        email: 'admin@lucky.draw',
        username: 'admin',
        hashedPassword: await auth.hashPassword('admin123'),
        isAdmin: true,
      },
    });
    console.log('Seeded admin user');
  }
}

app.listen(PORT, async () => {
  await seed();
  console.log(`Node.js Lucky Draw API listening on :${PORT}`);
  // Optionally schedule worker
  // worker.scheduleCleanup();
});
