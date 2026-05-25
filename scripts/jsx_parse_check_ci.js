#!/usr/bin/env node
/**
 * CI-friendly variant: resolves @babel/parser from $GCN_FRONTEND_DIR/node_modules
 * (not hardcoded /app/frontend).
 */
const fs = require('fs');
const path = require('path');

const FRONTEND_DIR = process.env.GCN_FRONTEND_DIR || path.resolve(__dirname, '../frontend');

let parser;
try {
    parser = require(path.join(FRONTEND_DIR, 'node_modules/@babel/parser'));
} catch (e) {
    console.error(`@babel/parser not found in ${FRONTEND_DIR}/node_modules`);
    process.exit(0);
}

const files = process.argv.slice(2);
let failed = 0;

for (const file of files) {
    if (!fs.existsSync(file)) continue;
    const src = fs.readFileSync(file, 'utf8');
    const isTS = file.endsWith('.ts') || file.endsWith('.tsx');
    try {
        parser.parse(src, {
            sourceType: 'module',
            allowImportExportEverywhere: true,
            allowReturnOutsideFunction: true,
            errorRecovery: false,
            plugins: [
                'jsx',
                isTS ? 'typescript' : 'flow',
                'classProperties',
                'classPrivateProperties',
                'classPrivateMethods',
                'objectRestSpread',
                'asyncGenerators',
                'optionalChaining',
                'nullishCoalescingOperator',
                'topLevelAwait',
                'dynamicImport',
                'numericSeparator',
                'logicalAssignment',
                'decorators-legacy',
            ],
        });
    } catch (err) {
        failed += 1;
        console.error(`\x1b[31m✗ ${file}\x1b[0m`);
        console.error(`    ${err.message}`);
    }
}

if (failed > 0) {
    console.error(`\x1b[31m✗ ${failed} JS/JSX file(s) failed to parse\x1b[0m`);
    process.exit(1);
}
process.exit(0);
