import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

// Custom metrics
let errorRate = new Rate('errors');
let responseTime = new Trend('response_time');

// Test configuration
export let options = {
  stages: [
    // Ramp up to 100 users over 2 minutes
    { duration: '2m', target: 100 },
    // Stay at 100 users for 3 minutes
    { duration: '3m', target: 100 },
    // Ramp up to 500 users over 3 minutes (5x expected peak)
    { duration: '3m', target: 500 },
    // Stay at 500 users for 5 minutes
    { duration: '5m', target: 500 },
    // Ramp up to 1000 users over 2 minutes (10x expected peak)
    { duration: '2m', target: 1000 },
    // Stay at 1000 users for 5 minutes (stress test)
    { duration: '5m', target: 1000 },
    // Ramp down over 2 minutes
    { duration: '2m', target: 0 },
  ],
  thresholds: {
    // HTTP request duration should be < 500ms for 95% of requests
    http_req_duration: ['p(95)<500'],
    // Error rate should be < 1%
    http_req_failed: ['rate<0.01'],
    // Custom error rate should be < 1%
    errors: ['rate<0.01'],
  },
  // Cloud execution configuration
  ext: {
    loadimpact: {
      projectID: __ENV.K6_PROJECT_ID || 'default',
      name: 'GCN Production Load Test'
    }
  }
};

// Base URL for the application
const BASE_URL = __ENV.BASE_URL || 'https://api.gcn-platform.com';

// Test data
const TEST_USERS = [
  { email: 'test-user-1@gcn-platform.com', password: 'testpass123' },
  { email: 'test-user-2@gcn-platform.com', password: 'testpass123' },
  // Add more test users as needed
];

// Authentication tokens cache
let authTokens = {};

// Setup function - runs before the test starts
export function setup() {
  console.log('Starting GCN Production Load Test');

  // Pre-authenticate test users
  for (let user of TEST_USERS) {
    let loginRes = http.post(`${BASE_URL}/api/auth/login`, {
      email: user.email,
      password: user.password,
    });

    if (loginRes.status === 200) {
      let responseBody = JSON.parse(loginRes.body);
      if (responseBody.token) {
        authTokens[user.email] = responseBody.token;
        console.log(`Authenticated user: ${user.email}`);
      }
    } else {
      console.log(`Failed to authenticate user: ${user.email}`);
    }
  }

  return { authTokens };
}

// Default function - main test scenario
export default function (data) {
  let token = getRandomAuthToken(data.authTokens);

  // Test 1: Health check
  let healthResponse = http.get(`${BASE_URL}/api/health`);
  checkHealthResponse(healthResponse, 'health_check');

  // Test 2: Get public content (feed)
  let feedResponse = http.get(`${BASE_URL}/api/feed`, {
    headers: token ? { 'Authorization': `Bearer ${token}` } : {}
  });
  checkApiResponse(feedResponse, 'get_feed');

  // Test 3: Search solutions
  let searchResponse = http.get(`${BASE_URL}/api/search?q=climate&solutions=true`, {
    headers: token ? { 'Authorization': `Bearer ${token}` } : {}
  });
  checkApiResponse(searchResponse, 'search_solutions');

  // Test 4: Get solution details (if search returned results)
  if (searchResponse.status === 200) {
    let searchData = JSON.parse(searchResponse.body);
    if (searchData.solutions && searchData.solutions.length > 0) {
      let solutionId = searchData.solutions[0].id;
      let solutionResponse = http.get(`${BASE_URL}/api/solutions/${solutionId}`, {
        headers: token ? { 'Authorization': `Bearer ${token}` } : {}
      });
      checkApiResponse(solutionResponse, 'get_solution_details');
    }
  }

  // Test 5: Get events
  let eventsResponse = http.get(`${BASE_URL}/api/events`, {
    headers: token ? { 'Authorization': `Bearer ${token}` } : {}
  });
  checkApiResponse(eventsResponse, 'get_events');

  // Test 6: API metrics (if authenticated)
  if (token) {
    let metricsResponse = http.get(`${BASE_URL}/api/metrics`);
    checkApiResponse(metricsResponse, 'get_metrics');
  }

  // Random sleep between 1-3 seconds to simulate user behavior
  sleep(Math.random() * 2 + 1);
}

// Helper function to get a random auth token
function getRandomAuthToken(tokens) {
  let emails = Object.keys(tokens);
  if (emails.length === 0) return null;

  let randomEmail = emails[Math.floor(Math.random() * emails.length)];
  return tokens[randomEmail];
}

// Helper function to check API responses
function checkApiResponse(response, operation) {
  let checkResult = check(response, {
    [`${operation}_status_ok`]: (r) => r.status === 200,
    [`${operation}_response_time_ok`]: (r) => r.timings.duration < 1000,
    [`${operation}_content_type_json`]: (r) => r.headers['Content-Type'] &&
      r.headers['Content-Type'].includes('application/json'),
  });

  // Track custom metrics
  errorRate.add(response.status >= 400);
  responseTime.add(response.timings.duration);

  if (!checkResult) {
    console.log(`Failed ${operation}: Status ${response.status}, Duration ${response.timings.duration}ms`);
  }
}

// Helper function to check health responses
function checkHealthResponse(response, operation) {
  let checkResult = check(response, {
    [`${operation}_status_ok`]: (r) => r.status === 200,
    [`${operation}_response_time_ok`]: (r) => r.timings.duration < 200,
  });

  errorRate.add(response.status !== 200);
  responseTime.add(response.timings.duration);

  if (!checkResult) {
    console.log(`Failed ${operation}: Status ${response.status}, Duration ${response.timings.duration}ms`);
  }
}

// Teardown function - runs after the test completes
export function teardown(data) {
  console.log('Load test completed');

  // Log final metrics summary
  console.log('Final metrics:');
  console.log(`- Error rate: ${errorRate.rate * 100}%`);
  console.log(`- Average response time: ${responseTime.avg}ms`);
  console.log(`- 95th percentile response time: ${responseTime.p(0.95)}ms`);
}

// Handle summary - runs after all tests complete
export function handleSummary(data) {
  let summary = {
    'stdout': textSummary(data, { indent: ' ', enableColors: true }),
    'report.json': JSON.stringify(data, null, 2),
  };

  // Generate HTML report
  summary['report.html'] = generateHtmlReport(data);

  return summary;
}

function generateHtmlReport(data) {
  return `
<!DOCTYPE html>
<html>
<head>
    <title>GCN Production Load Test Report</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .metric { background: #f5f5f5; padding: 10px; margin: 10px 0; border-radius: 5px; }
        .success { color: green; }
        .warning { color: orange; }
        .error { color: red; }
        table { border-collapse: collapse; width: 100%; }
        th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
        th { background-color: #f2f2f2; }
    </style>
</head>
<body>
    <h1>GCN Production Load Test Report</h1>
    <p><strong>Test Duration:</strong> ${data.metrics.iteration_duration.values.avg}ms average iteration</p>
    <p><strong>Total Requests:</strong> ${data.metrics.http_reqs.values.count}</p>

    <h2>Key Metrics</h2>
    <div class="metric">
        <strong>HTTP Request Duration (95th percentile):</strong>
        <span class="${data.metrics.http_req_duration.values['p(95)'] < 500 ? 'success' : 'warning'}">
            ${data.metrics.http_req_duration.values['p(95)']}ms
        </span>
    </div>

    <div class="metric">
        <strong>Error Rate:</strong>
        <span class="${data.metrics.http_req_failed.values.rate < 0.01 ? 'success' : 'error'}">
            ${(data.metrics.http_req_failed.values.rate * 100).toFixed(2)}%
        </span>
    </div>

    <div class="metric">
        <strong>Average Response Time:</strong> ${data.metrics.http_req_duration.values.avg.toFixed(2)}ms
    </div>

    <h2>HTTP Status Codes</h2>
    <table>
        <tr><th>Status Code</th><th>Count</th><th>Rate</th></tr>
        ${Object.entries(data.metrics)
          .filter(([key]) => key.startsWith('http_req_duration{'))
          .map(([key, value]) => {
            const statusMatch = key.match(/status:"(\d+)"/);
            if (statusMatch) {
              const status = statusMatch[1];
              return `<tr><td>${status}</td><td>${value.values.count}</td><td>${(value.values.rate * 100).toFixed(2)}%</td></tr>`;
            }
            return '';
          })
          .join('')}
    </table>

    <h2>Test Configuration</h2>
    <ul>
        <li><strong>Peak Load:</strong> 1,000 concurrent users (10x expected peak)</li>
        <li><strong>Test Duration:</strong> 22 minutes total</li>
        <li><strong>Thresholds:</strong> 95% of requests < 500ms, error rate < 1%</li>
    </ul>
</body>
</html>`;
}

function textSummary(data, options) {
  return `
     ✓ GCN Production Load Test Results
     ===================================

     Test Duration: ${Math.round(data.metrics.iteration_duration.values.avg)}ms avg iteration
     Total Requests: ${data.metrics.http_reqs.values.count}
     Failed Requests: ${data.metrics.http_req_failed.values.rate * 100}%

     Response Times:
     - Average: ${data.metrics.http_req_duration.values.avg}ms
     - 95th percentile: ${data.metrics.http_req_duration.values['p(95)']}ms
     - 99th percentile: ${data.metrics.http_req_duration.values['p(99)']}ms

     Threshold Results:
     ${data.metrics.http_req_duration.thresholds['p(95)<500'] ? '✅' : '❌'} Response time (95% < 500ms)
     ${data.metrics.http_req_failed.thresholds['rate<0.01'] ? '✅' : '❌'} Error rate (< 1%)

     Recommendations:
     ${data.metrics.http_req_duration.values['p(95)'] > 500 ? '⚠️  Consider optimizing slow endpoints' : '✅ Response times within acceptable range'}
     ${data.metrics.http_req_failed.values.rate > 0.01 ? '⚠️  Investigate high error rates' : '✅ Error rates acceptable'}
  `;
}