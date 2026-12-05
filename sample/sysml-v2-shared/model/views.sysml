package DroneViews {
    private import Views::*;

    view overview {
        expose Drone::drone::*;
        render asInterconnectionDiagram;
    }

    view internal {
        expose Drone::drone::**;
        render asInterconnectionDiagram;
    }
}
