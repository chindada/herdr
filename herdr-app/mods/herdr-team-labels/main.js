// Design: an optional overlay that applies one pending label request and
// shows its outcome. It does nothing while `herdr-app check` runs.
// Implementation: init hands the real mod API to applyRequest from
// labels.js; render shows the state, request ID and reason.
// Example: herdr-app do mod.open --name herdr-team-labels shows
// "Herdr team labels: applied r1 ok".
import { View, div } from "gpui-kit";
import { appHome, checking, panes, readTextFile, setShared, shared, spaces, theme, writeTextFile } from "herdr";
import { applyRequest } from "./labels.js";

export default class HerdrTeamLabels extends View {
  // Start the single request once, outside check mode, e.g. on mod.open.
  init(_props, cx) {
    this.result = null;
    if (checking()) return;
    cx.spawn(async (cx) => {
      this.result = await applyRequest({ appHome, readTextFile, writeTextFile, shared, setShared, spaces, panes })
        .catch(() => ({ state: "unresolved", reason: "error" }));
      cx.notify();
    });
  }

  // Show the outcome, e.g. "Herdr team labels: rejected r1 stale-mapping".
  render(_cx) {
    const t = theme();
    const r = this.result;
    const text = r ? ["Herdr team labels:", r.state, r.id, r.reason].filter(Boolean).join(" ") : "Herdr team labels: waiting";
    return div().size_full().p(12).bg(t.background).text_color(t.foreground).text_size(12).child(text);
  }
}
