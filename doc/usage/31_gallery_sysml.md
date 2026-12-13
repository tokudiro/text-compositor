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

## 複数のフェンスに分けて書く

1つのMarkdownにある、モデルを書いた`sysml`フェンスは、出てくる順に、1つのモデルとして読みます。文章をはさみながら、モデルを分けて書けます。各フェンスは、そのフェンス自身のビューを描きます。ビューが無いフェンスは、何も出しません。

同じ名前のパッケージを、別のフェンスに書くと、1つのパッケージにまとめます。後のフェンスから、前のフェンスの定義を、修飾名で参照できます。次の例は、1つ目のフェンスに状態の定義を、2つ目のフェンスにビューを書いています（1つ目は、図が出ません）。

````text
package Blinky {
    state def Cycle {
        entry; then off;
        state off;
        state on;
        transition first off then on;
        transition first on then off;
    }
}
````

```sysml
package Blinky {
    state def Cycle {
        entry; then off;
        state off;
        state on;
        transition first off then on;
        transition first on then off;
    }
}
```

状態の遷移を見ます。

````text
package Blinky {
    private import StandardViewDefinitions::*;
    view cycle : StateTransitionView {
        expose Blinky::Cycle::**;
    }
}
````

```sysml
package Blinky {
    private import StandardViewDefinitions::*;
    view cycle : StateTransitionView {
        expose Blinky::Cycle::**;
    }
}
```

1つのフェンスにビューを2つ書くと、2つの図が、宣言の順に並びます。

## 外部のモデルを章で共有する

モデルを`.sysml`ファイルに書き、設定の`inputs.sysml_model`で指すと、章のフェンスは、ビューを指定するだけになります。例は`sample/sysml-v2-shared/`と`sample/arc42-pot-sysml/`にあります。

たとえば、フェンスの1行目を`sysml {view="PotViews::overview" direction=LR}`にして、中身は空にします。
