/**
 * Auth helpers using bcrypt + jsonwebtoken.
 * lodash is imported to demonstrate a package with historical CVEs.
 */

const bcrypt = require('bcrypt');
const jwt = require('jsonwebtoken');
const _ = require('lodash'); // intentionally older version for CVE testing

const SECRET = process.env.SECRET_KEY || 'sbom-test-secret-key-change-in-prod';
const SALT_ROUNDS = 10;

async function hashPassword(password) {
  return bcrypt.hash(password, SALT_ROUNDS);
}

async function verifyPassword(password, hash) {
  return bcrypt.compare(password, hash);
}

function createToken(payload) {
  return jwt.sign(payload, SECRET, { expiresIn: '24h' });
}

function verifyToken(token) {
  return jwt.verify(token, SECRET);
}

// Example of using lodash (deep dependency / CVE surface)
function sanitizeUser(user) {
  return _.pick(user, ['id', 'email', 'username', 'isAdmin', 'createdAt']);
}

module.exports = {
  hashPassword,
  verifyPassword,
  createToken,
  verifyToken,
  sanitizeUser,
  SECRET,
};
