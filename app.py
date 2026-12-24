import asyncio
import os
from collections import Counter
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

st.set_page_config(page_title="AI Research Orchestrator", page_icon="🧬", layout="wide")

load_dotenv()
try:        # on Streamlit Cloud the settings are in the app's Secrets
    for name, value in st.secrets.items():
        if isinstance(value, (str, int)):
            os.environ.setdefault(name, str(value))
except FileNotFoundError:
    pass

from api.utils import auth
from database.database import get_database
from src.agents.writer_agent import CITATION_STYLES
from src.orchestration.orchestrator import DEPTHS, LimitReached, Orchestrator
from src.utils.cache import cache

ICONS = {"Research Agent": "🔍", "Analysis Agent": "📊", "Validation Agent": "✅", "Visualization Agent": "📈",
         "Writer Agent": "📝"}
EXAMPLES = ["Solar power in Pakistan", "Large language models in education", "Electric vehicle batteries"]

database = get_database()
state = st.session_state
state.setdefault("account", None)
state.setdefault("visitor_runs", [])
state.setdefault("run", None)


def saved_runs() -> list:
    """Finished runs, newest first: from the database for a user, from this visit for everyone else."""
    if state.account:
        return [entry["result"] for entry in database.list_runs(state.account["id"]) if entry["status"] == "completed"]
    return state.visitor_runs


def plain(text: str) -> str:
    """Text from the web, shown as it is and not as links, pictures or formulas."""
    for sign in "\\`*_[]<>#~$:":
        text = text.replace(sign, "\\" + sign)
    return text


# --- sidebar ---

def show_login() -> None:
    st.subheader("Your account")
    st.caption("Optional. Research works without one, but only an account keeps your history.")
    login_tab, register_tab = st.tabs(["Log in", "Register"])
    for tab, action in ((login_tab, "Log in"), (register_tab, "Register")):
        with tab, st.form(action):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password",
                                     help="At least 8 characters" if action == "Register" else None)
            if st.form_submit_button(action):
                try:
                    if action == "Register":
                        auth.register(database, email, password)
                    state.account = auth.login(database, email, password)
                except auth.AuthError as error:
                    st.error(str(error))
                else:
                    for run in state.visitor_runs:      # what the visitor did before logging in is kept
                        database.save_run(run["id"], state.account["id"], run["topic"], run["status"], "Finished", run)
                    state.visitor_runs = []
                    st.rerun()


with st.sidebar:
    if state.account:
        st.subheader("Your account")
        st.write(plain(state.account["email"]))
        if st.button("Log out"):
            state.account, state.run = None, None
            st.rerun()
    else:
        show_login()
    st.divider()
    st.subheader("The five agents")
    orchestrator = Orchestrator()
    for agent in orchestrator.agents:
        st.markdown(f"{ICONS[agent.name]} **{agent.name}**  \n{agent.role}")

st.title("🧬 AI Research Orchestrator")
st.write("Enter a topic. Five agents search for sources, find the key insights, check them against the sources, "
         "draw charts and write a report.")

research_tab, history_tab, analytics_tab, system_tab, help_tab = st.tabs(
    ["🔍 Research", "🗂️ History", "📊 Analytics", "⚙️ System", "📚 Help"])


# --- research ---

def do_research(topic: str, subtopics: list, depth: str, style: str) -> None:
    state.run = None
    with st.status("The agents are working...", expanded=True) as box:
        def on_step(name: str, text: str) -> None:
            if text:
                st.write(f"{ICONS[name]} **{name}** {text}")
            else:
                box.update(label=f"{name} is working...")

        try:
            run = asyncio.run(orchestrator.run(topic, subtopics, depth, style, on_step))
        except (ValueError, LimitReached) as error:
            box.update(label="Not started", state="error")
            st.error(str(error))
            return
        if run["status"] == "no_sources":
            box.update(label="No sources", state="error")
            st.warning(run["message"])
            return
        box.update(label=f"Finished in {run['seconds']} seconds", state="complete", expanded=False)
    state.run = run
    if state.account:
        database.save_run(run["id"], state.account["id"], run["topic"], run["status"], "Finished", run)
    else:
        state.visitor_runs.insert(0, run)


def show_run(run: dict, place: str) -> None:
    validation = run["validation"]
    st.subheader(plain(run["topic"]))
    columns = st.columns(4)
    columns[0].metric("Sources", len(run["sources"]))
    columns[1].metric("Websites", len({source["website"] for source in run["sources"]}))
    columns[2].metric("Insights", len(run["insights"]))
    columns[3].metric("Quality check", f"{validation['score']} / 100",
                      help="How well the report follows its sources. It does not say that the sources are right.")
    if run["overview"]:
        st.write(plain(run["overview"]))
    st.markdown("#### Key insights")
    for number, insight in enumerate(run["insights"], 1):
        st.markdown(f"{number}. {plain(insight['text'])} " + "".join(f"\\[{n}\\]" for n in insight["sources"]))
        if insight["problem"]:
            st.caption(f"⚠️ Check this: {plain(insight['problem'])}")
    st.caption(f"Method: {run['method']}")
    for note in run["notes"]:
        st.info(note)

    st.markdown("#### Sources")
    for source in run["sources"]:
        address = source["url"].replace("(", "%28").replace(")", "%29").replace(" ", "%20")
        st.markdown(f"{source['number']}. [{plain(source['title'])}]({address}), {plain(source['website'])}")

    with st.expander("Quality check"):
        for check in validation["checks"]:
            st.write(f"{'✅' if check['passed'] else '⚠️'} {check['name']}: {check['detail']}")
        for advice in validation["recommendations"]:
            st.write(f"Advice: {advice}")
    charts = [chart for chart in run["charts"] if Path(chart["path"]).exists()]
    if charts:
        with st.expander("Charts", expanded=True):
            for column, chart in zip(st.columns(2), charts):
                column.image(chart["path"], caption=chart["title"])

    pdf = Path(run["documents"]["pdf"])
    columns = st.columns(3)
    if pdf.exists():
        columns[0].download_button("Download report (PDF)", pdf.read_bytes(), "research_report.pdf", "application/pdf",
                                   key=f"pdf-{place}")
    columns[1].download_button("Download report (Markdown)", run["report"], "research_report.md", "text/markdown",
                               key=f"report-{place}")
    columns[2].download_button("Download summary", run["summary"], "summary.md", "text/markdown", key=f"summary-{place}")


with research_tab:
    st.write("Try an example, or write your own topic:")
    for column, example in zip(st.columns(len(EXAMPLES)), EXAMPLES):
        if column.button(example):
            state.topic = example
    topic = st.text_area("Topic", key="topic", max_chars=300, placeholder="For example: solar power in Pakistan")
    with st.expander("Settings"):
        subtopics = st.text_input("Subtopics (optional, up to 4, separated by commas)",
                                  placeholder="cost, government policy")
        depth = st.select_slider("Depth", DEPTHS, "Standard", help="More depth finds more sources and takes longer. "
                                 "Deep also searches for statistics and challenges.")
        style = st.selectbox("Citation style", CITATION_STYLES)
    if st.button("Start research", type="primary"):
        do_research(topic, subtopics.split(","), depth, style)
    if state.run:
        show_run(state.run, "new")

runs = saved_runs()

with history_tab:
    if not state.account:
        st.info("You are not logged in, so this list is empty again when you close the page.")
    if not runs:
        st.write("No research yet.")
    for run in runs:
        with st.expander(f"{plain(run['topic'])}, {run['started'].replace('T', ' ')[:16]}"):
            show_run(run, run["id"])
            if state.account and st.button("Delete from history", key=f"delete-{run['id']}"):
                database.delete_run(run["id"], state.account["id"])
                st.rerun()

with analytics_tab:
    if not runs:
        st.write("The numbers of your own research appear here after the first run.")
    else:
        columns = st.columns(4)
        columns[0].metric("Research runs", len(runs))
        columns[1].metric("Sources read", sum(len(run["sources"]) for run in runs))
        columns[2].metric("Average quality check", f"{sum(run['validation']['score'] for run in runs) / len(runs):.0f} / 100")
        columns[3].metric("Average time", f"{sum(run['seconds'] for run in runs) / len(runs):.0f} s")
        websites = Counter(source["website"] for run in runs for source in run["sources"]).most_common(10)
        chart = px.bar(pd.DataFrame(websites, columns=["Website", "Sources"]), x="Sources", y="Website", orientation="h",
                       text="Sources", title="Websites used most", color_discrete_sequence=["#4c51bf"],
                       height=120 + 35 * len(websites))
        chart.update_yaxes(autorange="reversed", title=None)
        chart.update_xaxes(visible=False)
        st.plotly_chart(chart)
        st.dataframe(pd.DataFrame([{"Topic": run["topic"], "Date": run["started"][:10], "Depth": run["depth"],
                                    "Sources": len(run["sources"]), "Insights": len(run["insights"]),
                                    "Quality check": run["validation"]["score"], "Seconds": run["seconds"]}
                                   for run in runs]), hide_index=True)

with system_tab:
    model = orchestrator.language_model
    st.write(f"**AI:** {model.provider if model else 'No key is set. Insights are key sentences from the sources.'}")
    st.write(f"**Database:** {database.kind}, {'works' if database.is_up() else 'does not answer'}")
    st.write(f"**Cache:** {cache.kind}")
    st.write("**Search:** free web search, then Wikipedia")

with help_tab:
    st.markdown("""
#### How to read a report
- The number after an insight, such as \\[2\\], is the source it comes from. Open the source before you rely on it.
- The quality check looks at four things: enough sources, different websites, every insight names a source, and every
  insight matches its source. It can't know if a source itself is right.
- Sources are short texts from search results and the first part of Wikipedia articles, not whole web pages.

#### API
Start the API with `uvicorn api.main:app` and open `http://localhost:8000/docs` to try every address.
""")
