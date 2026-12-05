// 章ごとのビュー。章のフェンスは、ここの名前を指す。
package PotViews {
    private import Views::*;

    view context { expose Pot::context::**; render asInterconnectionDiagram; }
    view overview { expose Pot::design::**; render asInterconnectionDiagram; }
    view sensing { expose Pot::sensing::**; render asInterconnectionDiagram; }
    view actuation { expose Pot::actuation::**; render asInterconnectionDiagram; }
    view operating { expose Pot::operating::**; render asInterconnectionDiagram; }
}
