# ライセンスと、関連する文書

## ライセンス

Obunzuは、MITライセンスで公開しています。商用利用も、無償で、制約なく、使えます。

Obunzuの配布物（ZIP）には、Electron（Chromiumを含む）・Python・Typst・フォント（Noto Sans JP）など、ほかのソフトウェアが、入っています。それぞれのライセンスの表記は、展開したフォルダの中の、次のファイルにあります。

| ファイル | 内容 |
| --- | --- |
| `licenses\THIRD-PARTY-NOTICES.md` | 同梱するソフトウェアの一覧（版・ライセンス・入手先） |
| `licenses\` | 各ライセンスの全文 |
| `LICENSE`・`LICENSES.chromium.html` | ElectronとChromiumのライセンス |

図を描くために、Typstの描画ライブラリ、CeTZを同梱しています。CeTZは、LGPL-3.0以降のライセンスです。改造せずに、別のフォルダ（`typst-packages\preview\cetz\`）のまま入れているため、別の版に、差し替えられます。ライセンスの全文は、そのフォルダの、`LICENSE`です。ソースは、[Typst Universe](https://typst.app/universe/package/cetz)と、[GitHub](https://github.com/cetz-package/cetz)にあります。Obunzuで作る図や、あなたの文書には、LGPLは、及びません。

PlantUML・Structurizrの図を描くために、Java（Eclipse Temurin JRE）・`plantuml.jar`・`structurizr-cli`一式（`structurizr-cli\lib\`。使わない部分は除いた、絞り込み版）も、同梱しています。`structurizr-cli`が使う`trove4j`は、LGPL-2.1以降のライセンスです。改造せずに、別のjarファイル（`structurizr-cli\lib\trove4j-1.0.20200330.jar`）のまま入れているため、同じ名前の別の版に、差し替えられます。ソースは、[GitHub](https://github.com/JetBrains/intellij-deps-trove4j)にあります。こちらも、Obunzuで作る図や、あなたの文書には、LGPLは、及びません。

SysML v2の図を描くために、OpenSysMLの`sysml`（`sysml\sysml.exe`。Apache-2.0）も、公式の実行ファイルのまま、同梱しています。この実行ファイルには、SysML v2の標準ライブラリ（EPL-2.0）と、線の経路を決めるlibavoid（LGPL-2.1以降）が含まれます。libavoidは、環境変数`OPENSYSML_LIBAVOID_WASM`で、別のモジュールに差し替えられます。ライセンスの全文は`licenses\sysml\`に、ソースの入手先は`licenses\THIRD-PARTY-NOTICES.md`にあります。Obunzuで作る図や、あなたの文書には、これらのライセンスは、及びません。

Mermaid・PlantUML・D2・Structurizr・Java・`sysml`も、Obunzuに、同梱しています。初回に取得するものは、ありません。

## 関連する文書

- [text-compositorの使い方ガイド](https://github.com/tokudiro/text-compositor/releases)（Releasesに、PDFがあります）: Markdownの書き方・図表・PDFの作り方。
- [Obunzuの開発者向けの説明](https://github.com/tokudiro/text-compositor/blob/master/viewer/README-ja.md): ソースからの実行・構成・テスト・環境変数。
- [配布物の詳細](https://github.com/tokudiro/text-compositor/blob/master/doc/viewer-distribution.md): 同梱物・大きさ・更新の方法。
