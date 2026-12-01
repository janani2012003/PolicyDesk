import { FormEvent, useCallback, useEffect, useState } from "react";
import { AgentResult, Answer, Ops, Ticket, User, api } from "./api";

/** Run a server call and keep track of "busy" and error messages in one place. */
function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const run = useCallback(async (work: () => Promise<void>) => {
    setBusy(true);
    setError("");
    try {
      await work();
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }, []);
  return { busy, error, run };
}

function Problem({ text }: { text: string }) {
  return text ? <p className="error" role="alert">{text}</p> : null;
}

function Login({ onDone }: { onDone: (user: User) => void }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const { busy, error, run } = useAction();
  const submit = (event: FormEvent) => {
    event.preventDefault();
    run(async () => onDone((await api.login(email, password)).user));
  };
  return (
    <section>
      <h2>Sign in</h2>
      <form onSubmit={submit}>
        <label htmlFor="email">Work email</label>
        <input id="email" type="email" autoComplete="username" required value={email}
          onChange={(e) => setEmail(e.target.value)} />
        <label htmlFor="password">Password</label>
        <input id="password" type="password" autoComplete="current-password" required
          value={password} onChange={(e) => setPassword(e.target.value)} />
        <button disabled={busy}>Sign in</button>
      </form>
      <Problem text={error} />
    </section>
  );
}

const STATUS_TEXT = {
  answered: "Answer",
  not_found: "Not found",
  blocked: "Not allowed",
  degraded: "Limited answer",
};

function Ask() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [voted, setVoted] = useState(false);
  const { busy, error, run } = useAction();
  const submit = (event: FormEvent) => {
    event.preventDefault();
    setAnswer(null);
    setVoted(false);
    run(async () => setAnswer(await api.ask(question)));
  };
  const vote = (rating: 1 | -1) =>
    run(async () => {
      await api.feedback(answer!.interaction_id, rating);
      setVoted(true);
    });
  return (
    <>
      <section>
        <h2>Ask about company policy</h2>
        <form onSubmit={submit}>
          <label htmlFor="question">Your question</label>
          <input id="question" required maxLength={500} value={question}
            onChange={(e) => setQuestion(e.target.value)} />
          <button disabled={busy}>{busy ? "Searching..." : "Ask"}</button>
        </form>
        <p className="note">
          Answers are written by software from your documents and can be wrong. Check the
          source before acting. Do not type personal details.
        </p>
        <Problem text={error} />
      </section>
      <div aria-live="polite">
        {answer && (
          <section>
            <h2>{STATUS_TEXT[answer.status]}</h2>
            <p className="answer">{answer.text}</p>
            {answer.citations.length > 0 && (
              <>
                <h3>Sources</h3>
                <ul>
                  {answer.citations.map((c) => (
                    <li key={c.number}>[{c.number}] {c.title}: {c.section}</li>
                  ))}
                </ul>
              </>
            )}
            {voted ? <p className="good">Thank you for the feedback.</p> : (
              <div className="row">
                <span>Was this useful?</span>
                <button className="quiet" onClick={() => vote(1)}>Yes</button>
                <button className="quiet" onClick={() => vote(-1)}>No</button>
              </div>
            )}
          </section>
        )}
      </div>
    </>
  );
}

function Helpdesk() {
  const [request, setRequest] = useState("");
  const [result, setResult] = useState<AgentResult | null>(null);
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [message, setMessage] = useState("");
  const { busy, error, run } = useAction();
  const load = useCallback(async () => setTickets((await api.tickets()).tickets), []);
  useEffect(() => { run(load); }, [run, load]);
  const submit = (event: FormEvent) => {
    event.preventDefault();
    setMessage("");
    run(async () => setResult(await api.agent(request)));
  };
  const confirm = () =>
    run(async () => {
      const ticket = await api.confirm(result!.pending!.token);
      setMessage(`Ticket ${ticket.id} created for the ${ticket.category} queue.`);
      setResult(null);
      await load();
    });
  return (
    <>
      <section>
        <h2>Helpdesk assistant</h2>
        <form onSubmit={submit}>
          <label htmlFor="request">What do you need?</label>
          <textarea id="request" rows={3} required maxLength={500} value={request}
            onChange={(e) => setRequest(e.target.value)} />
          <button disabled={busy}>Send</button>
        </form>
        <Problem text={error} />
        {message && <p className="good" role="status">{message}</p>}
      </section>
      <div aria-live="polite">
        {result && (
          <section>
            <h2>{result.pending ? "Check before sending" : "Reply"}</h2>
            <p className="answer">{result.text}</p>
            {result.pending && (
              <>
                <p><strong>Title:</strong> {result.pending.args.title}</p>
                <p><strong>Details:</strong> {result.pending.args.body}</p>
                <div className="row">
                  <button onClick={confirm} disabled={busy}>Create ticket</button>
                  <button className="quiet" onClick={() => setResult(null)}>Cancel</button>
                </div>
              </>
            )}
          </section>
        )}
      </div>
      <section>
        <h2>Tickets</h2>
        {tickets.length === 0 ? <p className="note">No tickets yet.</p> : (
          <table>
            <thead><tr><th>Number</th><th>Title</th><th>Queue</th><th>Status</th></tr></thead>
            <tbody>
              {tickets.map((t) => (
                <tr key={t.id}>
                  <td>{t.id}</td><td>{t.title}</td><td>{t.category}</td><td>{t.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </>
  );
}

function MyData() {
  const [message, setMessage] = useState("");
  const { busy, error, run } = useAction();
  const download = () =>
    run(async () => {
      const blob = new Blob([JSON.stringify(await api.exportData(), null, 2)],
        { type: "application/json" });
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = "my-policydesk-data.json";
      link.click();
      URL.revokeObjectURL(link.href);
      setMessage("Your data was downloaded.");
    });
  const erase = () => {
    if (!window.confirm("Erase the text of your questions and tickets? This is permanent."))
      return;
    run(async () => {
      const done = await api.eraseData();
      setMessage(`Erased ${done.questions} questions and ${done.tickets} tickets.`);
    });
  };
  return (
    <section>
      <h2>My data</h2>
      <p>You can download what PolicyDesk holds about you, or erase the text.</p>
      <div className="row">
        <button onClick={download} disabled={busy}>Download my data</button>
        <button className="quiet" onClick={erase} disabled={busy}>Erase my data</button>
      </div>
      <p className="note">
        Cookie use: one sign-in cookie that is needed for the service. No tracking cookies.
      </p>
      {message && <p className="good" role="status">{message}</p>}
      <Problem text={error} />
    </section>
  );
}

function Operations() {
  const [ops, setOps] = useState<Ops | null>(null);
  const { busy, error, run } = useAction();
  const load = useCallback(() => run(async () => setOps(await api.ops())), [run]);
  useEffect(() => { load(); }, [load]);
  const rows: [string, string][] = ops ? [
    ["Answers in 24 hours",
      Object.entries(ops.answers_24h).map(([k, v]) => `${k}: ${v}`).join(", ") || "none"],
    ["95th percentile latency", `${ops.p95_latency_ms_24h} ms`],
    ["Tokens this month", `${ops.tokens_month} of ${ops.token_budget}`],
    ["Estimated model cost this month", `$${ops.cost_usd_month.toFixed(4)}`],
    ["Feedback", `${ops.feedback.up} useful, ${ops.feedback.down} not useful`],
    ["Model", ops.model],
    ["Circuit breaker", ops.circuit],
    ["Audit log", ops.audit_chain_intact ? "chain intact" : "CHAIN BROKEN"],
  ] : [];
  return (
    <section>
      <h2>Operations</h2>
      <table>
        <tbody>
          {rows.map(([name, value]) => (
            <tr key={name}><th scope="row">{name}</th><td>{value}</td></tr>
          ))}
        </tbody>
      </table>
      <p><button className="quiet" onClick={load} disabled={busy}>Refresh</button></p>
      <Problem text={error} />
    </section>
  );
}

const PAGES = { ask: "Ask", help: "Helpdesk", data: "My data", ops: "Operations" };
type Page = keyof typeof PAGES;

export function App() {
  const [user, setUser] = useState<User | null>(null);
  const [checked, setChecked] = useState(false);
  const [page, setPage] = useState<Page>("ask");
  useEffect(() => {
    api.me().then((r) => setUser(r.user)).catch(() => {}).finally(() => setChecked(true));
  }, []);
  if (!checked) return <main><p>Loading...</p></main>;
  const signOut = async () => {
    await api.logout();
    setUser(null);
    setPage("ask");
  };
  const pages = (Object.keys(PAGES) as Page[]).filter(
    (p) => p !== "ops" || user?.role === "admin");
  return (
    <>
      <header>
        <h1>PolicyDesk</h1>
        {user && (
          <>
            <span>{user.email} ({user.role})</span>
            <button onClick={signOut}>Sign out</button>
          </>
        )}
      </header>
      {user && (
        <nav aria-label="Pages">
          {pages.map((p) => (
            <button key={p} className="quiet" onClick={() => setPage(p)}
              aria-current={page === p ? "page" : undefined}>{PAGES[p]}</button>
          ))}
        </nav>
      )}
      <main>
        {!user ? <Login onDone={setUser} />
          : page === "ask" ? <Ask />
          : page === "help" ? <Helpdesk />
          : page === "data" ? <MyData />
          : <Operations />}
      </main>
      <footer>Demonstration product with fictional company data.</footer>
    </>
  );
}
