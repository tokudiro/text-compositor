package Drone {
    port def PowerPort;

    part def Battery { port outp : PowerPort; }
    part def Controller { port inp : PowerPort; port ctl : PowerPort; }
    part def Motor { port inp : PowerPort; }

    part drone {
        part battery : Battery;
        part controller : Controller;
        part motor : Motor;

        connect battery.outp to controller.inp;
        connect controller.ctl to motor.inp;
    }
}
