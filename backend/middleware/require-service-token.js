const crypto = require('crypto');

/**
 * Transitional service-to-service authentication for all state-changing API
 * requests. Do not expose FINOPS_SERVICE_TOKEN to browser clients.
 *
 * This is an authentication gate, not tenant/object-level authorisation.
 * Account-scoped user authorisation requires a trusted user identity provider
 * and server-side account membership resolution.
 */
function requireServiceToken(req, res, next) {
  if (!['POST', 'PUT', 'PATCH', 'DELETE'].includes(req.method)) {
    return next();
  }

  const expected = process.env.FINOPS_SERVICE_TOKEN;
  if (typeof expected !== 'string' || expected.length < 32) {
    return res.status(503).json({
      success: false,
      data: null,
      message: 'Mutation API is unavailable: service authentication is not configured',
      timestamp: new Date().toISOString()
    });
  }

  const authorization = req.get('Authorization') || '';
  const match = authorization.match(/^Bearer ([^\s]+)$/);
  if (!match) {
    return res.status(401).json({
      success: false,
      data: null,
      message: 'Bearer service token required',
      timestamp: new Date().toISOString()
    });
  }

  const supplied = Buffer.from(match[1], 'utf8');
  const configured = Buffer.from(expected, 'utf8');
  if (supplied.length !== configured.length || !crypto.timingSafeEqual(supplied, configured)) {
    return res.status(401).json({
      success: false,
      data: null,
      message: 'Invalid service token',
      timestamp: new Date().toISOString()
    });
  }

  req.auth = { type: 'service' };
  return next();
}

module.exports = requireServiceToken;
