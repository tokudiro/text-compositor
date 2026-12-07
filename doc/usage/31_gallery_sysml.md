# SysML v2のギャラリー

`sysml`フェンスで描ける図の実例です。対応しているのは、内部接続図と状態遷移図です。使い方は「図表」の章の「SysML v2固有の注意点」を参照してください。`sysml`は既定で無効なので、`plugins: { sysml: true }`を指定します。

## 内部接続図

部品（`part`）と、ポートを結ぶ接続（`connect`）を描きます。ビューには`render asInterconnectionDiagram;`を書きます。この例は、属性`direction=LR`で、左から右に描いています。指定しなければ、上から下になります。

::: layout-left {left=50 right=50}
````text
package Lamp {
    private import Views::*;
    port def Power;
    part def Battery { port outp : Power; }
    part def Bulb { port inp : Power; }

    part lamp {
        part battery : Battery;
        part bulb : Bulb;
        connect battery.outp to bulb.inp;
    }

    view inside {
        expose Lamp::lamp::**;
        render asInterconnectionDiagram;
    }
}
````

```sysml {direction=LR}
package Lamp {
    private import Views::*;
    port def Power;
    part def Battery { port outp : Power; }
    part def Bulb { port inp : Power; }

    part lamp {
        part battery : Battery;
        part bulb : Bulb;
        connect battery.outp to bulb.inp;
    }

    view inside {
        expose Lamp::lamp::**;
        render asInterconnectionDiagram;
    }
}
```
:::

<!-- pagebreak -->

## 状態遷移図

状態（`state`）と遷移を描きます。ビューの型を`StateTransitionView`にして、`render`は書きません。

::: layout-left {left=50 right=50}
````text
package Lamp {
    private import StandardViewDefinitions::*;
    attribute def Press;

    state def Modes {
        entry; then off;
        state off;
        state on;
        transition first off accept Press then on;
        transition first on accept Press then off;
    }

    view modes : StateTransitionView {
        expose Lamp::Modes::**;
    }
}
````

```sysml
package Lamp {
    private import StandardViewDefinitions::*;
    attribute def Press;

    state def Modes {
        entry; then off;
        state off;
        state on;
        transition first off accept Press then on;
        transition first on accept Press then off;
    }

    view modes : StateTransitionView {
        expose Lamp::Modes::**;
    }
}
```
:::

## 外部のモデルを章で共有する

モデルを`.sysml`ファイルに書き、設定の`inputs.sysml_model`で指すと、章のフェンスは、ビューを指定するだけになります。例は`sample/sysml-v2-shared/`と`sample/arc42-pot-sysml/`にあります。

たとえば、フェンスの1行目を`sysml {view="PotViews::overview" direction=LR}`にして、中身は空にします。
