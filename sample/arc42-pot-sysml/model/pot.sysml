// 話題沸騰ポット（GOMA-1015型）を題材にした学習用のモデル。
// 題材の出典: 組込みソフトウェア管理者・技術者育成研究会（SESSAME）の要求仕様書。詳しくは、このサンプルのREADME.md。
package Pot {
    port def SignalPort;
    port def PowerPort;
    port def WaterPort;

    // ---- 3章: ポットと、外部の相手 ----
    part def User { port operate : SignalPort; port look : SignalPort; }
    part def Outlet { port supply : PowerPort; }
    part def Cup { port inlet : WaterPort; }

    // 外から見たポット。中身は、持たない
    part def ElectricPot {
        port operation : SignalPort;
        port indication : SignalPort;
        port power : PowerPort;
        port spout : WaterPort;
    }

    part context {
        part user : User;
        part outlet : Outlet;
        part cup : Cup;
        part pot : ElectricPot;

        connect user.operate to pot.operation;
        connect pot.indication to user.look;
        connect outlet.supply to pot.power;
        connect pot.spout to cup.inlet;
    }

    // ---- 5章 レベル1: ポットの内部 ----
    part def OperationPanel { port link : SignalPort; }
    part def SensorGroup { port readings : SignalPort; }
    part def ActuatorGroup { port commands : SignalPort; }
    part def Controller { port panel : SignalPort; port sense : SignalPort; port drive : SignalPort; }

    // 内部の構成。外から見た型（ElectricPot）と同じものの、中身を書く
    part design : ElectricPot {
        part panel : OperationPanel;
        part sensors : SensorGroup;
        part controller : Controller;
        part actuators : ActuatorGroup;

        connect panel.link to controller.panel;
        connect sensors.readings to controller.sense;
        connect controller.drive to actuators.commands;
    }

    // ---- 5章 レベル2 ----
    part def Device { port line : SignalPort; }

    part sensing {
        part lidSensor : Device;
        part fullSensor : Device;
        part levelSensors : Device;
        part thermistor : Device;
        part controller { port lid : SignalPort; port full : SignalPort; port level : SignalPort; port temperature : SignalPort; }

        connect lidSensor.line to controller.lid;
        connect fullSensor.line to controller.full;
        connect levelSensors.line to controller.level;
        connect thermistor.line to controller.temperature;
    }

    part actuation {
        part controller { port heating : SignalPort; port supplyControl : SignalPort; port pumping : SignalPort; port beep : SignalPort; }
        part heater : Device;
        part heaterSupply : Device;
        part pump : Device;
        part buzzer : Device;

        connect controller.heating to heater.line;
        connect controller.supplyControl to heaterSupply.line;
        connect controller.pumping to pump.line;
        connect controller.beep to buzzer.line;
    }

    part operating {
        part buttons : Device;
        part lamps : Device;
        part display : Device;
        part levelMeter : Device;
        part controller { port input : SignalPort; port lamp : SignalPort; port text : SignalPort; port meter : SignalPort; }

        connect buttons.line to controller.input;
        connect controller.lamp to lamps.line;
        connect controller.text to display.line;
        connect controller.meter to levelMeter.line;
    }
}
