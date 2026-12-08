import { useEffect, useMemo, useState } from 'react'
import './v1.css'

const API = import.meta.env.VITE_BACKEND_URL || 'http://localhost:8000'
const ACTIVE = new Set(['created', 'queued', 'running'])

function scoreTone(score) {
  if (score == null) return 'neutral'
  return score >= 90 ? 'good' : score >= 70 ? 'warn' : 'bad'
}

export default function V1App() {
  const [profiles, setProfiles] = useState([])
  const [file, setFile] = useState(null)
  const [profileId, setProfileId] = useState('')
  const [articleType, setArticleType] = useState('research')
  const [submissionStage, setSubmissionStage] = useState('initial')
  const [run, setRun] = useState(null)
  const [recentRuns, setRecentRuns] = useState([])
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const selectedProfile = useMemo(
    () => profiles.find((profile) => profile.rule_set_id === profileId),
    [profiles, profileId],
  )

  useEffect(() => {
    fetch(`${API}/v1/rule-profiles`)
      .then((response) => response.ok ? response.json() : Promise.reject(new Error('Could not load profiles.')))
      .then((data) => {
        setProfiles(data)
        setProfileId((current) => current || data[0]?.rule_set_id || '')
      })
      .catch((reason) => setError(reason.message))
    refreshQueue()
  }, [])

  async function refreshQueue() {
    try {
      const response = await fetch(`${API}/v1/runs?limit=10`)
      if (!response.ok) throw new Error('Could not load the reviewer queue.')
      setRecentRuns(await response.json())
    } catch (reason) {
      setError(reason.message)
    }
  }

  async function openRun(runId) {
    setError('')
    try {
      const response = await fetch(`${API}/v1/runs/${runId}`)
      if (!response.ok) throw new Error('Could not open this run.')
      setRun(await response.json())
    } catch (reason) {
      setError(reason.message)
    }
  }

  useEffect(() => {
    const runId = run?.run_id
    const runStatus = run?.status
    if (!runId || !ACTIVE.has(runStatus)) return undefined
    const poll = () => {
      fetch(`${API}/v1/runs/${runId}`)
        .then((response) => response.ok ? response.json() : Promise.reject(new Error('Could not refresh this run.')))
        .then(setRun)
        .catch((reason) => setError(reason.message))
    }
    poll()
    const intervalId = window.setInterval(poll, 1000)
    return () => window.clearInterval(intervalId)
  }, [run?.run_id, run?.status])

  async function submit(event) {
    event.preventDefault()
    setError('')
    if (!file || !selectedProfile) {
      setError('Choose an approved profile and a DOCX manuscript first.')
      return
    }
    setSubmitting(true)
    const data = new FormData()
    data.append('file', file)
    data.append('journal_profile_id', selectedProfile.profile_key)
    data.append('rule_set_id', selectedProfile.rule_set_id)
    data.append('article_type', articleType)
    data.append('submission_stage', submissionStage)
    try {
      const response = await fetch(`${API}/v1/runs`, { method: 'POST', body: data })
      const body = await response.json()
      if (!response.ok) throw new Error(body.detail || 'The run could not be created.')
      setRun(body)
      refreshQueue()
    } catch (reason) {
      setError(reason.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="v1-shell">
      <header className="v1-header">
        <div>
          <p className="eyebrow">Verified manuscript workflow</p>
          <h1>Agent PaperPal</h1>
          <p className="subtitle">Evidence-backed DOCX formatting with an auditable run trace.</p>
        </div>
        <a href={`${API}/docs`} target="_blank" rel="noreferrer">API docs ↗</a>
      </header>

      <section className="v1-grid">
        <form className="v1-card" onSubmit={submit}>
          <h2>Start a verified run</h2>
          <label>Approved rule profile
            <select value={profileId} onChange={(event) => setProfileId(event.target.value)}>
              {profiles.map((profile) => <option key={profile.rule_set_id} value={profile.rule_set_id}>{profile.display_name}</option>)}
            </select>
          </label>
          {selectedProfile && <p className="profile-proof">Snapshot: <code>{selectedProfile.rules_sha256.slice(0, 16)}…</code><br /><a href={selectedProfile.source_url} target="_blank" rel="noreferrer">Governing guidance ↗</a></p>}
          <label>Manuscript (.docx)
            <input type="file" accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document" onChange={(event) => setFile(event.target.files?.[0] || null)} />
          </label>
          <div className="two-col">
            <label>Article type
              <select value={articleType} onChange={(event) => setArticleType(event.target.value)}><option value="research">Research article</option><option value="review">Review article</option></select>
            </label>
            <label>Submission stage
              <select value={submissionStage} onChange={(event) => setSubmissionStage(event.target.value)}><option value="initial">Initial submission</option><option value="revision">Revision</option></select>
            </label>
          </div>
          <button disabled={submitting || !profiles.length}>{submitting ? 'Queueing…' : 'Format and verify'}</button>
          {error && <p className="error" role="alert">{error}</p>}
        </form>

        <section className="v1-card result-card" aria-live="polite">
          {!run ? <EmptyState /> : <RunTrace run={run} />}
        </section>
      </section>

      <section className="queue-card" aria-label="Recent reviewer queue">
        <div className="queue-heading"><div><p className="eyebrow">Reviewer workflow</p><h2>Recent runs</h2></div><button className="secondary" type="button" onClick={refreshQueue}>Refresh queue</button></div>
        {!recentRuns.length ? <p className="queue-empty">No durable runs are available yet.</p> : <div className="queue-table" role="table"><div className="queue-row queue-labels" role="row"><span>Run</span><span>Profile</span><span>Status</span><span>Score</span><span></span></div>{recentRuns.map((queuedRun) => <div className="queue-row" role="row" key={queuedRun.run_id}><code>{queuedRun.run_id.slice(0, 18)}...</code><span>{queuedRun.journal_profile_id}</span><span className={`status ${scoreTone(queuedRun.compliance_score)}`}>{queuedRun.status.replace('_', ' ')}</span><span>{queuedRun.compliance_score ?? '-'}</span><button className="open-run" type="button" onClick={() => openRun(queuedRun.run_id)}>Review</button></div>)}</div>}
      </section>
    </main>
  )
}

function EmptyState() {
  return <div className="empty"><h2>Run evidence will appear here</h2><p>Every stage is recorded: intake, queueing, worker execution, and artifact verification.</p></div>
}

function RunTrace({ run }) {
  const verification = run.verification_report
  return <>
    <div className="result-heading"><div><p className="eyebrow">Run {run.run_id.slice(0, 12)}</p><h2>{run.status.replace('_', ' ')}</h2></div><strong className={`score ${scoreTone(run.compliance_score)}`}>{run.compliance_score ?? '—'}<small>/100</small></strong></div>
    <dl className="run-meta"><div><dt>Source hash</dt><dd><code>{run.source_sha256.slice(0, 16)}…</code></dd></div><div><dt>Rule snapshot</dt><dd><code>{run.rule_snapshot_sha256?.slice(0, 16) || '—'}…</code></dd></div><div><dt>Coverage</dt><dd>{run.verification_coverage ?? 0}%</dd></div></dl>
    <h3>Lifecycle trace</h3>
    <ol className="trace">{(run.events || []).map((event) => <li key={event.sequence}><span>{event.sequence}</span><div><strong>{event.event_type.replaceAll('_', ' ')}</strong><small>{event.stage} · {new Date(event.created_at).toLocaleTimeString()}</small></div></li>)}</ol>
    {verification && <><h3>Verification evidence</h3><ul className="checks">{verification.checks.map((check) => <li key={check.id} className={check.status}><span>{check.status === 'pass' ? '✓' : '!'}</span>{check.id.replaceAll('_', ' ')} <small>Expected: {String(check.expected)}</small></li>)}</ul></>}
    {run.formatted_object_key && <a className="download" href={`${API}/v1/runs/${run.run_id}/artifact`}>Download verified DOCX</a>}
  </>
}
