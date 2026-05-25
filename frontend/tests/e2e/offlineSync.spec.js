// Test file for offline sync endpoint
import { test, expect } from '@playwright/test';

test.describe('Offline Sync API', () => {
  test('POST /api/offline/sync should process actions', async ({ request }) => {
    // Login first to get auth
    const loginResponse = await request.post('/api/auth/login', {
      data: {
        email: 'test@example.com',
        password: 'password123'
      }
    });
    
    expect(loginResponse.ok()).toBeTruthy();
    const cookie = loginResponse.headers()['set-cookie'];
    
    // Send sync request
    const syncResponse = await request.post('/api/offline/sync', {
      headers: {
        'Content-Type': 'application/json',
        'Cookie': cookie
      },
      data: {
        actions: [{
          id: 1,
          type: 'profile_update',
          endpoint: '/api/profile',
          method: 'PUT',
          data: {
            updates: { bio: 'Updated bio' },
            baseVersion: 0
          },
          createdAt: new Date().toISOString(),
          updatedAt: new Date().toISOString(),
          retryCount: 0,
          maxRetries: 3,
          status: 'pending',
          priority: 'normal'
        }],
        clientId: 'test-client-123'
      }
    });
    
    expect(syncResponse.ok()).toBeTruthy();
    const result = await syncResponse.json();
    
    expect(result.success).toBe(true);
    expect(result.results).toHaveLength(1);
    expect(result.results[0].id).toBe(1);
    expect(['success', 'conflict']).toContain(result.results[0].status);
  });

  test('GET /api/offline/status should return sync status', async ({ request }) => {
    const loginResponse = await request.post('/api/auth/login', {
      data: {
        email: 'test@example.com',
        password: 'password123'
      }
    });
    
    const cookie = loginResponse.headers()['set-cookie'];
    
    const statusResponse = await request.get('/api/offline/status', {
      headers: {
        'Cookie': cookie
      }
    });
    
    expect(statusResponse.ok()).toBeTruthy();
    const status = await statusResponse.json();
    
    expect(status.userId).toBeDefined();
    expect(status.serverTime).toBeDefined();
    expect(status.supportedActions).toBeDefined();
    expect(Array.isArray(status.supportedActions)).toBe(true);
  });
});