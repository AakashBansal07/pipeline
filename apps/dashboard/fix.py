import pathlib, re
txt = pathlib.Path("src/main.jsx").read_text(encoding="utf-8")
rep = """function BudgetGraph({ overruns }) {
  const maxVal = Math.max(...overruns.map(o => Math.max(Number(o.budget), Number(o.actual))));
  return (
    <div style={{ display: "flex", alignItems: "flex-end", height: "200px", gap: "20px", marginTop: "20px", borderBottom: "1px solid #ccc", paddingBottom: "10px", marginBottom: "30px" }}>
      {overruns.map(x => {
        const bH = maxVal > 0 ? (Number(x.budget) / maxVal) * 100 : 0;
        const aH = maxVal > 0 ? (Number(x.actual) / maxVal) * 100 : 0;
        return (
          <div key={x.segment_id} style={{ display: "flex", gap: "4px", height: "100%", alignItems: "flex-end", flex: 1, justifyContent: "center", position: "relative" }}>
            <div style={{ width: "40%", height: `${bH}%`, background: "#eee", borderRadius: "4px 4px 0 0" }} title={`Budget: ${x.budget}`} />
            <div style={{ width: "40%", height: `${aH}%`, background: x.status === "RED" ? "#f43f5e" : x.status === "YELLOW" ? "#eab308" : "#10b981", borderRadius: "4px 4px 0 0" }} title={`Actual: ${x.actual}`} />
            <div style={{ position: "absolute", bottom: "-20px", fontSize: "10px", color: "#666", width: "200%", textAlign: "center", whiteSpace: "nowrap" }}>{x.segment_id}</div>
          </div>
        );
      })}
    </div>
  );
}

function Overview"""
txt = re.sub(r'function BudgetGraph.*?\n\s*function Overview', rep, txt, flags=re.DOTALL)
if 'function BudgetGraph' not in txt:
    txt = txt.replace('function Overview({ d, seed, upload }) {', rep + '({ d, seed, upload }) {')
    txt = txt.replace('<div className="bars">', '<BudgetGraph overruns={d.overruns} />\n          <div className="bars">')
pathlib.Path("src/main.jsx").write_text(txt, encoding="utf-8")
