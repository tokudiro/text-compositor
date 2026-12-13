'use strict';
// VS Codeの拡張（vscode/）の.vsixを作る（#699）。
//   node scripts/build-vsix.js        → dist/obunzu-preview.vsix
//
// .vsixは、`extension.vsixmanifest`・`[Content_Types].xml`・`extension/`を入れたZIPである。依存パッケージがないため、
// `vsce`は使わず、ここで作る。Obunzuと共通のモジュール（viewer/src/）は、`extension/shared/`に写す。

const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const viewerDir = path.resolve(__dirname, '..');
const repoDir = path.resolve(viewerDir, '..');
const extensionDir = path.join(repoDir, 'vscode');

// vscode/src/が`shared(...)`で読むモジュール。足したら、ここにも足す（viewer/test/vscode-extension.test.jsが確かめる）
const SHARED = ['github-export.js', 'i18n.js', 'mermaid-host.js', 'obunzu-location.js', 'python.js', 'worker-client.js'];

const TAR = process.platform === 'win32' && process.env.SystemRoot
  ? path.join(process.env.SystemRoot, 'System32', 'tar.exe')
  : 'tar';

const CONTENT_TYPES = `<?xml version="1.0" encoding="utf-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="json" ContentType="application/json"/>
  <Default Extension="js" ContentType="application/javascript"/>
  <Default Extension="md" ContentType="text/markdown"/>
  <Default Extension="txt" ContentType="text/plain"/>
  <Default Extension="vsixmanifest" ContentType="text/xml"/>
</Types>
`;

const escapeXml = (text) => String(text).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

function manifest(pkg) {
  // `package.json`の`%鍵%`は、VS Codeが置き換える。マニフェストは置き換えられないため、英語を入れる
  const nls = JSON.parse(fs.readFileSync(path.join(extensionDir, 'package.nls.json'), 'utf8'));
  const text = (value) => String(value).replace(/^%(.+)%$/, (all, key) => nls[key] ?? all);
  return `<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">
  <Metadata>
    <Identity Language="en-US" Id="${escapeXml(pkg.name)}" Version="${escapeXml(pkg.version)}" Publisher="${escapeXml(pkg.publisher)}"/>
    <DisplayName>${escapeXml(text(pkg.displayName))}</DisplayName>
    <Description xml:space="preserve">${escapeXml(text(pkg.description))}</Description>
    <Properties>
      <Property Id="Microsoft.VisualStudio.Code.Engine" Value="${escapeXml(pkg.engines.vscode)}"/>
      <Property Id="Microsoft.VisualStudio.Code.ExtensionKind" Value="${escapeXml(pkg.extensionKind.join(','))}"/>
    </Properties>
  </Metadata>
  <Installation>
    <InstallationTarget Id="Microsoft.VisualStudio.Code"/>
  </Installation>
  <Dependencies/>
  <Assets>
    <Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/>
    <Asset Type="Microsoft.VisualStudio.Services.Content.Details" Path="extension/README.md" Addressable="true"/>
  </Assets>
</PackageManifest>
`;
}

/** @param {string} outFile 作る.vsix @param {string} version Obunzuと同じバージョンにする */
function buildVsix(outFile, version) {
  const stage = fs.mkdtempSync(path.join(os.tmpdir(), 'obunzu-vsix-'));
  try {
    const target = path.join(stage, 'extension');
    for (const name of ['src', 'media']) fs.cpSync(path.join(extensionDir, name), path.join(target, name), { recursive: true });
    for (const name of ['README.md', 'README-ja.md', 'package.nls.json', 'package.nls.ja.json']) fs.copyFileSync(path.join(extensionDir, name), path.join(target, name));
    fs.copyFileSync(path.join(repoDir, 'LICENSE'), path.join(target, 'LICENSE.txt'));
    fs.mkdirSync(path.join(target, 'shared'));
    for (const name of SHARED) fs.copyFileSync(path.join(viewerDir, 'src', name), path.join(target, 'shared', name));
    const pkg = { ...JSON.parse(fs.readFileSync(path.join(extensionDir, 'package.json'), 'utf8')), version };
    fs.writeFileSync(path.join(target, 'package.json'), `${JSON.stringify(pkg, null, 2)}\n`);
    fs.writeFileSync(path.join(stage, 'extension.vsixmanifest'), manifest(pkg));
    fs.writeFileSync(path.join(stage, '[Content_Types].xml'), CONTENT_TYPES);

    fs.mkdirSync(path.dirname(outFile), { recursive: true });
    // tarの`-a`は、拡張子で形式を決めるため、.zipで作ってから、名前を変える
    const zip = `${outFile}.zip`;
    fs.rmSync(zip, { force: true });
    execFileSync(TAR, ['-a', '-c', '-f', zip, '-C', stage, 'extension.vsixmanifest', '[Content_Types].xml', 'extension'], { stdio: 'inherit' });
    fs.rmSync(outFile, { force: true });
    fs.renameSync(zip, outFile);
  } finally {
    fs.rmSync(stage, { recursive: true, force: true });
  }
}

module.exports = { SHARED, buildVsix, manifest };

if (require.main === module) {
  const out = path.join(viewerDir, 'dist', 'obunzu-preview.vsix');
  buildVsix(out, require(path.join(viewerDir, 'package.json')).version);
  console.log(out);
}
