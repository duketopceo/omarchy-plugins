import QtQuick
import Quickshell
import "Fan" as Fan

ShellRoot {
  Fan.Panel { id: widget; manageIpc: false }
  Timer {
    interval: 1000; running: true
    onTriggered: {
      var button = null
      for (var i = 0; i < widget.children.length; i++) {
        var child = widget.children[i]
        if (typeof child.activeColor !== "undefined" && typeof child.text === "string") { button = child; break }
      }
      if (!button) { console.log("FAN_REVIEW_FAIL no button"); Qt.quit(); return }
      widget.memPct = 50; widget.cpuTemp = "40°C"; widget.currentMode = "high"
      widget.tempWarnC = 65; widget.tempCriticalC = 85
      var normal = !button.active
      widget.cpuTemp = "69°C"
      var warning = button.active && button.activeColor.toString() === widget.accent.toString()
      widget.cpuTemp = "90°C"
      var critical = button.active && button.activeColor.toString() === widget.urgent.toString()
      var now = 1000000
      widget.applyHelperStatus(JSON.stringify({version: widget.expectedHelperVersion, mode: "auto", controllable: true, updated_at: 995}), now)
      var fresh = widget.fanControl && widget.helperState === "ok" && widget.helperHint().indexOf("not yet been verified") >= 0
      widget.pendingMode = "high"; widget.pendingUntil = now + 6000
      widget.applyHelperStatus(JSON.stringify({version: widget.expectedHelperVersion, mode: "auto", controllable: true, updated_at: 995}), now)
      var pending = widget.currentMode === "auto" && widget.pendingMode === "high"
      widget.applyHelperStatus(JSON.stringify({version: widget.expectedHelperVersion, mode: "high", controllable: true, manual_control_verified: true, updated_at: 999}), now)
      var applied = widget.currentMode === "high" && widget.pendingMode === "" && widget.manualControlVerified === true
      widget.applyHelperStatus(JSON.stringify({version: widget.expectedHelperVersion, mode: "high", controllable: true, manual_control_verified: true, updated_at: 984}), now)
      var stale = !widget.fanControl && widget.helperState === "stale" && widget.helperHint().indexOf("stale") >= 0
      widget.applyHelperStatus(JSON.stringify({version: widget.expectedHelperVersion, mode: "high", controllable: true}), now)
      var missingTime = !widget.fanControl && widget.helperState === "stale"
      console.log((normal && warning && critical && fresh && pending && applied && stale && missingTime ? "FAN_REVIEW_PASS" : "FAN_REVIEW_FAIL") + " normal=" + normal + " warning=" + warning + " critical=" + critical + " fresh=" + fresh + " pending=" + pending + " applied=" + applied + " stale=" + stale + " missingTime=" + missingTime)
      Qt.quit()
    }
  }
}
