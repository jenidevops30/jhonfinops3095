const request = require('supertest');
const app = require('../server');

describe('shared mutation authentication', () => {
  const originalToken = process.env.FINOPS_SERVICE_TOKEN;
  const validToken = 'test-service-token-with-at-least-32-characters';

  beforeEach(() => {
    process.env.FINOPS_SERVICE_TOKEN = validToken;
  });

  afterAll(() => {
    if (originalToken === undefined) {
      delete process.env.FINOPS_SERVICE_TOKEN;
    } else {
      process.env.FINOPS_SERVICE_TOKEN = originalToken;
    }
  });

  test('keeps the liveness endpoint public', async () => {
    const response = await request(app).get('/health');
    expect(response.status).toBe(200);
  });

  test('rejects an unauthenticated resource mutation', async () => {
    const response = await request(app).post('/api/resources').send({});
    expect(response.status).toBe(401);
  });

  test('rejects an invalid service token', async () => {
    const response = await request(app)
      .post('/api/resources')
      .set('Authorization', 'Bearer invalid-token')
      .send({});
    expect(response.status).toBe(401);
  });

  test('allows an authenticated request to reach route validation', async () => {
    const response = await request(app)
      .post('/api/resources')
      .set('Authorization', `Bearer ${validToken}`)
      .send({});
    expect(response.status).toBe(400);
    expect(response.body.message).toMatch(/Invalid resource data/);
  });

  test('rejects mutations when the server token is not configured', async () => {
    delete process.env.FINOPS_SERVICE_TOKEN;
    const response = await request(app).post('/api/dashboard/refresh').send({});
    expect(response.status).toBe(503);
  });

  test('protects dashboard refresh mutations as well as resource mutations', async () => {
    const response = await request(app).post('/api/dashboard/refresh').send({});
    expect(response.status).toBe(401);
  });
});
