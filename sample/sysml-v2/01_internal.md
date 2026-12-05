# SysML v2の内部接続図

`sysml`フェンスには、モデルと、描くビューを1つ書く。

```sysml
package DroneSystem {
    private import ScalarValues::*;
    private import Views::*;

    port def PowerPort;

    part def Battery { port outp : PowerPort; }
    part def Controller { port inp : PowerPort; port ctl : PowerPort; }
    part def Motor { port inp : PowerPort; }
    part def Airframe;

    part drone {
        part airframe : Airframe;
        part battery : Battery;
        part controller : Controller;
        part motors : Motor[4];

        connect battery.outp to controller.inp;
        connect controller.ctl to motors.inp;
    }

    view internal {
        expose DroneSystem::drone::**;
        render asInterconnectionDiagram;
    }
}
```
