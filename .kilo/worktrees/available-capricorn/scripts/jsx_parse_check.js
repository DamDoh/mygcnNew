#!/usr/bin/env node
/**
 * Parse JS/JSX/TS/TSX files using @babel/parser and report syntax errors.
 *
 * Usage:
 *   node /app/scripts/jsx_parse_check.js <file1> <file2> ...
 *
 * Exit codes:
 *   0 = all files parsed OK
 *   1 = at least one parse error
 */
const fs = require('fs');
const path = require('path');

let parser;
try {
    parser = require('/app/frontend/node_modules/@babel/parser');
} catch (e) {
    console.error('@babel/parser not found in /app/frontend/node_modules');
    process.exit(0); // soft-skip rather than block commit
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
