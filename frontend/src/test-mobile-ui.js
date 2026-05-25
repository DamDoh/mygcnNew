/**
 * Mobile UI Test Script
 * This script verifies that mobile UI components are properly integrated
 */

console.log('=== Mobile UI Integration Test ===\n');

// Test 1: Check if mobile components exist
console.log('Test 1: Checking mobile component imports...');
const fs = require('fs');
const path = require('path');

const components = [
  'frontend/src/components/common/MobileTopBar.jsx',
  'frontend/src/components/common/MobileBottomTabBar.jsx',
  'frontend/src/components/common/ProfileDrawer.jsx'
];

components.forEach(comp => {
  const fullPath = path.join(process.cwd(), comp);
  if (fs.existsSync(fullPath)) {
    console.log(`✓ ${comp} exists`);
  } else {
    console.log(`✗ ${comp} NOT FOUND`);
  }
});

// Test 2: Check if pages have mobile components integrated
console.log('\nTest 2: Checking page integrations...');
const pages = [
  'frontend/src/components/pages/FeedPage.jsx',
  'frontend/src/components/pages/ProfilePage.jsx',
  'frontend/src/components/pages/SettingsPage.jsx',
  'frontend/src/components/pages/SolutionsPage.jsx',
  'frontend/src/components/pages/EventsPage.jsx',
  'frontend/src/components/pages/CouncilRoomsPage.jsx',
  'frontend/src/components/pages/LeaderboardPage.jsx'
];

pages.forEach(page => {
  const fullPath = path.join(process.cwd(), page);
  if (fs.existsSync(fullPath)) {
    const content = fs.readFileSync(fullPath, 'utf8');
    const hasMobileTopBar = content.includes('MobileTopBar');
    const hasMobileBottomTabBar = content.includes('MobileBottomTabBar');
    
    if (hasMobileTopBar && hasMobileBottomTabBar) {
      console.log(`✓ ${page} has both mobile components`);
    } else if (hasMobileTopBar || hasMobileBottomTabBar) {
      console.log(`⚠ ${page} has partial mobile integration`);
    } else {
      console.log(`✗ ${page} missing mobile components`);
    }
  }
});

// Test 3: Check App.js integration
console.log('\nTest 3: Checking App.js integration...');
const appPath = path.join(process.cwd(), 'frontend/src/App.js');
if (fs.existsSync(appPath)) {
  const appContent = fs.readFileSync(appPath, 'utf8');
  const hasMobileTopBar = appContent.includes('MobileTopBar');
  const hasMobileBottomTabBar = appContent.includes('MobileBottomTabBar');
  
  if (hasMobileTopBar && hasMobileBottomTabBar) {
    console.log('✓ App.js has mobile components');
  } else {
    console.log('✗ App.js missing mobile components');
  }
}

// Test 4: Check CSS for mobile styles
console.log('\nTest 4: Checking mobile CSS...');
const cssPath = path.join(process.cwd(), 'frontend/src/App.css');
if (fs.existsSync(cssPath)) {
  const cssContent = fs.readFileSync(cssPath, 'utf8');
  const hasMobileStyles = cssContent.includes('mobile-top-bar') || 
                          cssContent.includes('mobile-bottom-tab-bar') ||
                          cssContent.includes('@media (max-width: 767px)');
  
  if (hasMobileStyles) {
    console.log('✓ Mobile CSS styles found');
  } else {
    console.log('✗ Mobile CSS styles missing');
  }
}

// Test 5: Check manifest.json
console.log('\nTest 5: Checking PWA manifest...');
const manifestPath = path.join(process.cwd(), 'frontend/public/manifest.json');
if (fs.existsSync(manifestPath)) {
  const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
  console.log(`✓ Manifest found: ${manifest.name}`);
  console.log(`  Display: ${manifest.display}`);
  console.log(`  Theme color: ${manifest.theme_color}`);
  console.log(`  Icons: ${manifest.icons.length} icons`);
} else {
  console.log('✗ manifest.json NOT FOUND');
}

// Test 6: Check service worker
console.log('\nTest 6: Checking service worker...');
const swPath = path.join(process.cwd(), 'frontend/public/sw.js');
if (fs.existsSync(swPath)) {
  const swContent = fs.readFileSync(swPath, 'utf8');
  const hasInstallHandler = swContent.includes('install');
  const hasFetchHandler = swContent.includes('fetch');
  
  if (hasInstallHandler && hasFetchHandler) {
    console.log('✓ Service worker has install and fetch handlers');
  } else {
    console.log('⚠ Service worker may be incomplete');
  }
} else {
  console.log('✗ sw.js NOT FOUND');
}

console.log('\n=== Test Complete ===');
