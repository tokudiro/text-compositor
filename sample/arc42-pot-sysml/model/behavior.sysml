// 6章の振る舞い。温度の制御の状態と、その遷移。
package PotBehavior {
    attribute def LidClosed;
    attribute def BoilCompleted;
    attribute def BoilRequested;
    attribute def ControlStopped;
    attribute def ErrorDetected;

    state def Modes {
        entry; then idle;
        state idle;
        state boiling;
        state keeping;
        state error;

        transition first idle accept LidClosed then boiling;
        transition first boiling accept BoilCompleted then keeping;
        transition first keeping accept BoilRequested then boiling;
        transition first boiling accept ControlStopped then idle;
        transition first keeping accept ControlStopped then idle;
        transition first boiling accept ErrorDetected then error;
        transition first keeping accept ErrorDetected then error;
    }
}
