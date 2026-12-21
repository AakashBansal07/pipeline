import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";
const API = import.meta.env.VITE_API_URL || "http://localhost:8000",
  money = (x) =>
    `₹${Number(x || 0).toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
function Loader() {
  return (
    <div className="loading">
      <div className="wheel-and-hamster">
        <div className="wheel" />
        <div className="hamster">
          <div className="hamster__body" />
          <div className="hamster__head">
            <div className="hamster__ear" />
            <div className="hamster__eye" />
          </div>
        </div>
        <div className="spoke" />
      </div>
      <b>Syncing your Tally ledger…</b>
    </div>
  );
}

function BudgetGraph({ overruns }) {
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

function Overview({ d, seed, upload }) {
  let k = d.kpis,
    p = Math.min((Number(k.actual_spend) / Number(k.total_budget)) * 100, 100);
  return (
    <>
      <section className="hero">
        <div>
          <p className="eyebrow">TOTAL PROJECT EXPOSURE</p>
          <h2>{money(k.total_budget)}</h2>
          <p>
            <span className="trend">↑ 12.8%</span> committed against approved
            budgets
          </p>
        </div>
        <div className="ring" style={{ "--progress": `${p}%` }}>
          <div>
            <b>{p.toFixed(0)}%</b>
            <small>utilised</small>
          </div>
        </div>
      </section>
      <section className="metric-grid">
        <article>
          <p>Actual spend</p>
          <h3>{money(k.actual_spend)}</h3>
          <small>From Tally purchase vouchers</small>
        </article>
        <article>
          <p>Budget variance</p>
          <h3 className={Number(k.variance) > 0 ? "warning" : ""}>
            {money(k.variance)}
          </h3>
          <small>Live SQL aggregation by segment</small>
        </article>
        <article>
          <p>Vouchers ingested</p>
          <h3>{d.transactions.length}</h3>
          <small>Validated double-entry records</small>
        </article>
        <article className="action-card">
          <p>Demo or real data</p>
          <button className="button mini" onClick={seed}>
            Load demo data
          </button>
          <label className="small-upload">
            or upload XML
            <input type="file" accept=".xml" onChange={upload} />
          </label>
        </article>
      </section>
      <section className="panels">
        <article className="panel variance">
          <p className="eyebrow">COST PERFORMANCE</p>
          <h2>Segment variance</h2>
          <BudgetGraph overruns={d.overruns} />
          <div className="bars">
            {d.overruns.map((x) => {
              let n = Math.min(
                (Number(x.actual) / Number(x.budget)) * 100,
                100,
              );
              return (
                <div className="bar-row" key={x.segment_id}>
                  <div className="bar-label">
                    <b>{x.segment_name}</b>
                    <span className={x.status.toLowerCase()}>{x.status}</span>
                  </div>
                  <div className="track">
                    <i
                      style={{ width: `${n}%` }}
                      className={x.status.toLowerCase()}
                    />
                  </div>
                  <small>
                    {money(x.actual)} <em>/ {money(x.budget)}</em>
                  </small>
                </div>
              );
            })}
          </div>
        </article>
        <article className="panel tally-panel">
          <p className="eyebrow">TALLY PRIME CONNECTOR</p>
          <h2>Import health</h2>
          <div className="sync-status">
            <span className="pulse" />
            Ready for XML export
          </div>
          <p>
            Export Day Book as XML Data Interchange, then upload it here. Every
            voucher is decomposed into SQL header and debit/credit line records.
          </p>
          <div className="import-stats">
            <b>{d.runs.length}</b>
            <span>import runs</span>
            <b>{d.runs.reduce((n, r) => n + r.rejected, 0)}</b>
            <span>rejections</span>
          </div>
        </article>
      </section>
    </>
  );
}
function Imports({ d, upload, result }) {
  return (
    <section className="page">
      <div className="page-title">
        <div>
          <p className="eyebrow">AUDIT TRAIL</p>
          <h2>Tally imports</h2>
          <p>
            Every XML voucher is expanded into a voucher header and individual
            SQL ledger lines.
          </p>
        </div>
      </div>
      <label className="drop-zone">
        ↥<b>Choose a Tally XML export</b>
        <span>XML Data Interchange · click to browse</span>
        <input type="file" accept=".xml" onChange={upload} />
      </label>
      <div className="how">
        <b>Tally Prime export steps</b>
        <span>
          Day Book → Alt+F2 (period) → Alt+E → Current → Configure → File
          Format: XML (Data Interchange) → Include dependent masters: Yes →
          Export.
        </span>
      </div>
      {result && (
        <article className="result-card">
          <b>
            Import completed: {result.inserted} inserted · {result.skipped}{" "}
            duplicates skipped · {result.rejected} rejected
          </b>
          <div>
            {result.accepted_vouchers.map((x) => (
              <span key={x.guid}>
                ✓ {x.voucher} → {x.vendor}
              </span>
            ))}
            {result.rejected_records.map((x) => (
              <span className="bad" key={x.guid}>
                × {x.guid}: {x.reason}
              </span>
            ))}
          </div>
        </article>
      )}
      <article className="panel table-panel">
        <h3>Ingestion runs</h3>
        <table>
          <thead>
            <tr>
              <th>FILE</th>
              <th>PARSED</th>
              <th>INSERTED</th>
              <th>SKIPPED</th>
              <th>REJECTED</th>
            </tr>
          </thead>
          <tbody>
            {d.runs.map((r) => (
              <tr key={r.id}>
                <td>
                  <b>{r.file_name}</b>
                </td>
                <td>{r.parsed}</td>
                <td className="good">{r.inserted}</td>
                <td>{r.skipped}</td>
                <td className={r.rejected ? "bad" : ""}>{r.rejected}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </article>
      <article className="panel table-panel">
        <h3>Rejected records</h3>
        {d.rejected.length ? (
          <table>
            <thead>
              <tr>
                <th>GUID</th>
                <th>REASON</th>
                <th>DETAIL</th>
              </tr>
            </thead>
            <tbody>
              {d.rejected.map((r) => (
                <tr key={r.id}>
                  <td>{r.guid || "—"}</td>
                  <td className="bad">{r.reason_code}</td>
                  <td>{r.reason_text}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div className="empty">No rejected records yet.</div>
        )}
      </article>
    </section>
  );
}
function Transactions({ d, getTransactions }) {
  const [rows, setRows] = useState(d.transactions),
    [segment, setSegment] = useState(""),
    [vendor, setVendor] = useState(""),
    [selected, setSelected] = useState(null),
    [message, setMessage] = useState("");
  async function filter() {
    let r = await getTransactions(segment, vendor);
    setRows(r);
    setMessage(`${r.length} voucher${r.length === 1 ? "" : "s"} found`);
  }
  function clear() {
    setSegment("");
    setVendor("");
    setRows(d.transactions);
    setMessage("Filters cleared");
  }
  async function detail(id) {
    setSelected(
      await fetch(`${API}/api/transactions/${id}`, {
        headers: { Authorization: "Bearer " + d.token },
      }).then((r) => r.json()),
    );
  }
  return (
    <section className="page">
      <div className="page-title">
        <div>
          <p className="eyebrow">SQL VOUCHER LEDGER</p>
          <h2>Transactions</h2>
          <p>
            Filter records, then click a row to inspect the complete
            debit/credit decomposition.
          </p>
        </div>
      </div>
      <div className="filters">
        <input
          list="segments"
          placeholder="Segment (e.g. SEG-A)"
          value={segment}
          onChange={(e) => setSegment(e.target.value)}
        />
        <datalist id="segments">
          {d.options.segments.map((x) => (
            <option key={x} value={x} />
          ))}
        </datalist>
        <input
          list="vendors"
          placeholder="Vendor ledger"
          value={vendor}
          onChange={(e) => setVendor(e.target.value)}
        />
        <datalist id="vendors">
          {d.options.vendors.map((x) => (
            <option key={x} value={x} />
          ))}
        </datalist>
        <button className="button mini" onClick={filter}>
          Search
        </button>
        <button className="clear" onClick={clear}>
          Clear
        </button>
      </div>
      <p className="filter-status">
        {message || `${rows.length} vouchers shown`}
      </p>
      <article className="panel table-panel">
        <table>
          <thead>
            <tr>
              <th>VOUCHER</th>
              <th>TYPE</th>
              <th>VENDOR LEDGER</th>
              <th>SEGMENT</th>
              <th>DATE</th>
              <th>AMOUNT</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((x) => (
              <tr className="click-row" onClick={() => detail(x.id)} key={x.id}>
                <td>
                  <b>{x.voucher}</b>
                  <small>Click to inspect</small>
                </td>
                <td>
                  <span className="segment">{x.type}</span>
                </td>
                <td>{x.vendor}</td>
                <td>{x.segment}</td>
                <td>{x.date}</td>
                <td>
                  <b>{money(x.amount)}</b>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </article>
      {selected && (
        <div className="modal-backdrop" onClick={() => setSelected(null)}>
          <article className="modal panel" onClick={(e) => e.stopPropagation()}>
            <button className="close" onClick={() => setSelected(null)}>
              ×
            </button>
            <p className="eyebrow">{selected.type} · TALLY GUID</p>
            <h2>{selected.voucher}</h2>
            <p className="mono">{selected.guid}</p>
            <table>
              <thead>
                <tr>
                  <th>LEDGER</th>
                  <th>SEGMENT</th>
                  <th>DEBIT</th>
                  <th>CREDIT</th>
                </tr>
              </thead>
              <tbody>
                {selected.lines.map((l, i) => (
                  <tr key={i}>
                    <td>{l.ledger}</td>
                    <td>{l.segment || "—"}</td>
                    <td>{money(l.debit)}</td>
                    <td>{money(l.credit)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="balance">
              ✓ Debit = Credit: validated before SQL insert.
            </p>
          </article>
        </div>
      )}
    </section>
  );
}
function Payables({ d }) {
  const [bucket, setBucket] = useState("total"),
    keys = {
      total: "Outstanding",
      "0_30": "0–30 days",
      "31_60": "31–60 days",
      "61_90": "61–90 days",
      "90_plus": "90+ days",
    },
    rows = d.aging.filter((x) => bucket === "total" || Number(x[bucket]) !== 0);
  return (
    <section className="page">
      <div className="page-title">
        <div>
          <p className="eyebrow">ACCOUNTS PAYABLE</p>
          <h2>Vendor payables</h2>
          <p>
            Purchase credits less payment debits, grouped by how long they have
            been outstanding.
          </p>
        </div>
      </div>
      <div className="aging-explainer">
        {Object.entries(keys).map(([k, name]) => (
          <button
            onClick={() => setBucket(k)}
            className={bucket === k ? "selected" : ""}
            key={k}
          >
            {name}
          </button>
        ))}
      </div>
      <p className="filter-status">
        Showing {rows.length} vendors · {keys[bucket]}
      </p>
      <article className="panel table-panel">
        <table>
          <thead>
            <tr>
              <th>VENDOR LEDGER</th>
              <th>0–30</th>
              <th>31–60</th>
              <th>61–90</th>
              <th>90+</th>
              <th>OUTSTANDING</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((x) => (
              <tr key={x.vendor}>
                <td>
                  <b>{x.vendor}</b>
                </td>
                <td>{money(x["0_30"])}</td>
                <td>{money(x["31_60"])}</td>
                <td>{money(x["61_90"])}</td>
                <td className={Number(x["90_plus"]) ? "bad" : ""}>
                  {money(x["90_plus"])}
                </td>
                <td>
                  <b>{money(x.total)}</b>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </article>
      <p className="sql-note">
        SQL method: Purchase voucher credit increases a vendor payable; Payment
        voucher debit reduces it.
      </p>
    </section>
  );
}
function App() {
  const [token, setToken] = useState(""),
    [username, setUsername] = useState("accountant"),
    [password, setPassword] = useState("demo-password"),
    [d, setD] = useState(),
    [page, setPage] = useState("Overview"),
    [loading, setLoading] = useState(false),
    [error, setError] = useState(""),
    [result, setResult] = useState(null);
  const headers = { Authorization: "Bearer " + token };
  async function load() {
    setLoading(true);
    try {
      let n = [
          "kpis",
          "cost-overruns",
          "recent-transactions",
          "ingestion-runs",
          "rejected-records",
          "vendor-aging",
          "filter-options",
        ],
        v = await Promise.all(
          n.map((x) =>
            fetch(`${API}/api/${x}`, { headers }).then((r) => r.json()),
          ),
        );
      setD({
        kpis: v[0],
        overruns: v[1],
        transactions: v[2],
        runs: v[3],
        rejected: v[4],
        aging: v[5],
        options: v[6],
      });
    } catch {
      setError("Cannot reach API on port 8000.");
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => {
    if (token) load();
  }, [token]);
  async function login(e) {
    e.preventDefault();
    let r = await fetch(`${API}/api/auth/login`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    if (!r.ok) return setError("Invalid credentials");
    setToken((await r.json()).access_token);
  }
  async function seed() {
    await fetch(`${API}/api/demo-data`, { method: "POST", headers });
    await load();
    setPage("Overview");
  }
  async function upload(e) {
    let f = e.target.files?.[0];
    if (!f) return;
    setLoading(true);
    let form = new FormData();
    form.append("file", f);
    let r = await fetch(`${API}/api/ingest`, {
      method: "POST",
      headers,
      body: form,
    });
    if (!r.ok) {
      setError("Upload failed. Sign in as accountant and choose valid XML.");
    } else {
      setResult(await r.json());
      setPage("Tally imports");
    }
    await load();
  }
  async function getTransactions(s, v) {
    let q = new URLSearchParams();
    if (s) q.set("segment_id", s);
    if (v) q.set("vendor", v);
    return fetch(`${API}/api/recent-transactions?${q}`, { headers }).then((r) =>
      r.json(),
    );
  }
  if (!token)
    return (
      <main className="login-screen">
        <div className="brand-mark">PL</div>
        <h1>
          Pipe<span>Ledger</span>
        </h1>
        <p>Financial clarity for every metre of pipeline.</p>
        <form onSubmit={login}>
          <label>
            Work account
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
            />
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
          <button className="button">Enter command centre →</button>
        </form>
        {error && <small>{error}</small>}
        <em>Demo: accountant · demo-password</em>
      </main>
    );
  if (loading || !d) return <Loader />;
  d.token = token;
  let content =
    page === "Overview" ? (
      <Overview d={d} seed={seed} upload={upload} />
    ) : page === "Tally imports" ? (
      <Imports d={d} upload={upload} result={result} />
    ) : page === "Transactions" ? (
      <Transactions d={d} getTransactions={getTransactions} />
    ) : (
      <Payables d={d} />
    );
  return (
    <div className="app-shell">
      <aside>
        <div className="sidebar-brand">
          <div className="brand-mark">PL</div>
          <div>
            <b>PipeLedger</b>
            <small>CONTROL ROOM</small>
          </div>
        </div>
        <nav>
          {["Overview", "Tally imports", "Transactions", "Vendor payables"].map(
            (x) => (
              <button
                className={page === x ? "active" : ""}
                key={x}
                onClick={() => setPage(x)}
              >
                <span>{x === "Overview" ? "◈" : "◌"}</span>
                {x}
              </button>
            ),
          )}
        </nav>
        <div className="side-footer">
          <span className="live-dot" /> Tally XML import ready
          <br />
          <small>SQL ledger connected</small>
        </div>
      </aside>
      <main className="dashboard">
        <header>
          <div>
            <p className="eyebrow">PROJECT CONTROL / FY 2026–27</p>
            <h1>{page}</h1>
            <p className="subhead">
              Tally Prime accounting data, structured for project decisions.
            </p>
          </div>
          <div className="header-actions">
            <label className="import-label">
              ↥ Import Tally XML
              <input type="file" accept=".xml" onChange={upload} />
            </label>
            <button className="avatar" onClick={() => setToken("")}>
              AB
            </button>
          </div>
        </header>
        {error && <div className="notice">{error}</div>}
        {content}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")).render(<App />);
