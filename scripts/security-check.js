const fs = require('fs');
const path = require('path');

const mainPath = path.resolve(__dirname, '..', 'electron', 'main.js');
const mainContent = fs.readFileSync(mainPath, 'utf-8');

let pass = 0;
let fail = 0;

const checks = [
  { name: 'contextIsolation: true', pattern: /contextIsolation:\s*true/ },
  { name: 'nodeIntegration: false', pattern: /nodeIntegration:\s*false/ },
  { name: 'enableRemoteModule: false', pattern: /enableRemoteModule:\s*false/ },
  { name: 'sandbox: true', pattern: /sandbox:\s*true/ },
];

for (const check of checks) {
  if (check.pattern.test(mainContent)) {
    console.log(`PASS: ${check.name}`);
    pass++;
  } else {
    console.log(`FAIL: ${check.name}`);
    fail++;
  }
}

console.log(`\n${pass} / ${pass + fail} checks passed`);

if (fail > 0) {
  process.exit(1);
}