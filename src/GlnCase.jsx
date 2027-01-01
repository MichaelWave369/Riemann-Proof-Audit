import React, {useState} from 'react';
import { ArrowUpRight, Clipboard, Check, CircleAlert } from 'lucide-react';
import gln from '../profiles/gln.json';

const command = 'python tools/audit_gln.py --comparator comparator.json --challenge Challenge.lean --out-plan plan.gln.json';

export default function GlnCase() {
  const [copy, setCopy] = useState('');
  const ext = gln.external_snapshot;
  const metrics = [
    [gln.target_count, 'Named export roots', '29 main + 3,829 auxiliary'],
    [gln.initial_batches, 'Planned batches', '64 auxiliary roots per initial batch'],
    [ext.declarations, 'Reported declarations', 'MIT full export; not our replay'],
  ];
  async function copyCommand() {
    try { await navigator.clipboard.writeText(command); setCopy('Copied'); }
    catch { setCopy('Copy unavailable; select the command manually.'); }
  }
  return <section className="section-inner gln-case">
    <div className="section-title">
      <div><div className="eyebrow"><span className="eyebrow-line"/>LANGLANDS / GL(n) · R02</div>
      <h2>Langlands reciprocity audit</h2>
      <p>Independent read-only intake for the anonymous submission. Source identity and plan coverage are distinct from proof validity.</p></div>
      <span className="status-pill amber"><span className="status-dot"/>No local proof verdict</span>
    </div>
    <div className="gln-status glass-panel">
      <div className="mini-label">MIT AUDIT · HISTORICAL SNAPSHOT · {ext.as_of_utc.replace('T',' ').replace('Z',' UTC')}</div>
      <h3>{ext.passed} of {ext.total} checks reported passing</h3>
      <div className="gln-checks" role="img" aria-label="Six passed, two capacity-limited without verdict, zero rejected">
        {Array.from({length:ext.total}, (_,i)=><span key={i} className={i<ext.passed?'passed':'pending'}>{i<ext.passed?'Pass':'No verdict'}</span>)}
      </div>
      <p>{ext.capacity_no_verdict} capacity-limited checks without verdict; {ext.rejected} reported rejections. This is an attributed, dated external result, not a live feed or a PHI369 kernel replay.</p>
      <a className="text-link" href={gln.mit_audit} target="_blank" rel="noopener noreferrer">MIT verification record <ArrowUpRight size={15}/></a>
    </div>
    <div className="gln-metrics">
      {metrics.map(([n,title,detail])=><div className="metric glass-panel" key={title}><div className="metric-num">{n.toLocaleString('en-US')}</div><div className="metric-title">{title}</div><div className="metric-small">{detail}</div></div>)}
    </div>
    <div className="workbench-grid">
      <div className="glass-panel gln-card">
        <span className="mini-label">PINNED SOURCE IDENTITY</span>
        <h3>Two different roles</h3>
        <p><code>{gln.challenge_module}.lean</code> is the statement template. Its {gln.challenge_sorry_token_matches} text matches for <code>sorry</code> are expected review context, not a finding against the solution. Token counting is heuristic.</p>
        <p><code>{gln.solution_module}</code> is the submitted solution module. Solution inspection, axiom checks, export equivalence, kernel replay and mathematical review: <strong>NOT RUN locally.</strong></p>
        <a className="text-link" href={gln.upstream} target="_blank" rel="noopener noreferrer">Pinned source · {gln.pin.commit} <ArrowUpRight size={15}/></a>
        <dl className="gln-digests">
          <dt>Comparator SHA-256</dt><dd><code>{gln.pin.comparator_sha256}</code></dd>
          <dt>Challenge SHA-256</dt><dd><code>{gln.pin.challenge_sha256}</code></dd>
          <dt>Exact initial R01 plan SHA-256</dt><dd><code>{gln.r01_plan_sha256}</code></dd>
        </dl>
      </div>
      <div className="glass-panel gln-card">
        <span className="mini-label">OFFLINE OPERATOR WORKBENCH</span>
        <h3>Reproduce the intake</h3>
        <p>Obtain the small comparator and challenge files from the pinned upstream revision. No full export or Lean installation is needed.</p>
        <div className="gln-command"><code>{command}</code><button className="ghost-btn" onClick={copyCommand} aria-label="Copy GLn intake command">{copy==='Copied'?<Check size={16}/>:<Clipboard size={16}/>} {copy==='Copied'?'Copied':'Copy'}</button></div>
        <p role="status">{copy==='Copied'?'Command copied.':copy}</p>
        <p>The CLI prints an evidence receipt and writes the initial R01 plan only to a new path. Add <code>--plan</code> with the existing R01 file to compare exact bytes.</p>
        <div className="detail-disclaimer"><CircleAlert size={16}/><span>A root partition is not dependency closure, declaration equivalence or a successful proof check. No affiliation with MIT or the anonymous submitter is implied.</span></div>
      </div>
    </div>
  </section>;
}
