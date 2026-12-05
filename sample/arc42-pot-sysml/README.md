# 電子ポットのarc42文書（SysML v2版）

1つのSysML v2のモデル（`model/`）を、arc42の3章・5章・6章で共有する例である。

```
text-compositor --config sample/arc42-pot-sysml/text-compositor.config.yaml
```

## 題材の出典と、利用の条件

題材は、組込みソフトウェア管理者・技術者育成研究会（SESSAME）が作成した「話題沸騰ポット（GOMA-1015型）要求仕様書 第7版」である。  
Copyright (C) 組込みソフトウェア管理者・技術者育成研究会  
配布元: <https://www.sessame.jp/workinggroup/WorkingGroup2/POT_Specification.htm>

- このサンプルは、仕様書の本文・図・クリップアートを、転載していない。モデルと説明は、このサンプルのために書いた。
- 数値と要求の内容は、仕様書にもとづく。仕様書の正しい内容は、配布元の文書で確認すること。
- **題材の部分は、このリポジトリのMITライセンスの対象外である。** 営利目的で複製・利用する場合は、事前にSESSAMEの承諾が必要である。
- 制御部の分け方・品質目標・設計判断（ADR）は、このサンプルが独自に置いたもので、仕様書の内容ではない。
