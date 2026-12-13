'use strict';
// Obunzu（viewer/src/）と共通のモジュールを読む。.vsixでは`shared/`に写してあり（viewer/scripts/build-vsix.js）、
// リポジトリから直接動かすとき（--extensionDevelopmentPath）は、viewer/src/を読む。
const fs = require('node:fs');
const path = require('node:path');

const packaged = path.join(__dirname, '..', 'shared');
const source = fs.existsSync(packaged) ? packaged : path.join(__dirname, '..', '..', 'viewer', 'src');

module.exports = (name) => require(path.join(source, name));
