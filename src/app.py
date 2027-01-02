# file: src/app.py
"""Web demo.  Run it with:  .venv/Scripts/python -m streamlit run src/app.py --server.address localhost"""
import joblib
import streamlit as st

from detector import CLEAR, PHISHING, ROOT, check_email, check_link, load_models, read_eml
from explain_url import explain
from url_features import feature_table

EXAMPLES = {
    "Phishing example": (
        "Subject: Your account is limited\n\nDear customer,\n\nWe noticed unusual activity. Your account will be suspended "
        "within 24 hours unless you confirm your password here:\n"
        "http://paypal.account-verify.example.com/wp-content/login.php?id=a8f9e7d6c5b4a392"
    ),
    "Ordinary example": (
        "Subject: Lunch tomorrow\n\nHi Ana,\n\nLunch at two tomorrow? This is the dish I told you about:\n"
        "https://en.wikipedia.org/wiki/Paella\n\nSee you!"
    ),
}


@st.cache_resource
def models():
    return load_models(), joblib.load(ROOT / "models" / "url_tree.joblib")


def show_verdict(verdict, detail):
    box = {PHISHING: st.error, CLEAR: st.success}.get(verdict, st.warning)
    box(f"**{verdict}**  \n{detail}")


def show_link(link):
    # st.code shows the address as plain text, so nobody can open it by accident
    st.code(link["url"][:300], language=None, wrap_lines=True)
    state = {"trusted": "On the trusted list", "invalid": "Not a valid link"}.get(link["status"])
    st.caption(state or f"{'Alarm' if link['alarm'] else 'No alarm'}: phishing score {link['score']:.0%}")
    if link["signs"]:
        st.write("Contains " + "; ".join(link["signs"]) + ".")


def show_email(result):
    show_verdict(result["verdict"], f"{sum(result['alarms'].values())} of 3 checks raised an alarm.")
    columns = st.columns(3)
    values = {
        "wording": ("Wording", f"{result['words']:.0%}"),
        "indicators": ("Phishing indicators", f"{result['indicators']:.0%}"),
        "links": ("Links with an alarm", f"{sum(link['alarm'] for link in result['links'])} of {len(result['links'])}"),
    }
    for column, (name, (title, value)) in zip(columns, values.items()):
        column.metric(title, value, border=True)
        column.caption("Alarm" if result["alarms"][name] else "No alarm")
    if result["phrases"]:
        st.subheader("Phrases found")
        for name, phrases in result["phrases"].items():
            st.text(f"{name.capitalize()}: {', '.join(phrases[:8])}")
    if result["links"]:
        st.subheader("Links")
        for link in result["links"][:10]:
            show_link(link)
        if len(result["links"]) > 10:
            st.caption(f"{len(result['links']) - 10} more links were checked but are not shown.")
    if result["links_skipped"]:
        st.warning(f"{result['links_skipped']} links were not checked because this email has too many.")


def check_and_show(read, saved):
    try:
        show_email(check_email(*read(), models=saved))
    except ValueError as error:
        st.info(str(error))


def email_tab(saved):
    use_file = st.radio("Email source", ["Text", "File"], horizontal=True, label_visibility="collapsed") == "File"
    if use_file:
        file = st.file_uploader("An .eml file", type="eml", help="Your mail program can usually save a message as .eml")
        if st.button("Check file", type="primary", disabled=file is None):
            check_and_show(lambda: read_eml(file.getvalue()), saved)
        return
    for column, (name, example) in zip(st.columns(2), EXAMPLES.items()):
        if column.button(name, width="stretch"):
            st.session_state["email"] = example
    text = st.text_area("Email text", key="email", height=220, max_chars=100_000, placeholder="Paste the subject and the message")
    if st.button("Check email", type="primary"):
        check_and_show(lambda: (text, None), saved)


def link_tab(saved, tree):
    url = st.text_input("Link", max_chars=2000, placeholder="Paste a link. It will not be opened.").strip()
    if not st.button("Check link", type="primary"):
        return
    if not url:
        st.info("Paste a link first.")
        return
    link = check_link(url, saved, level=saved["links"].alarm_level)
    if link["status"] == "invalid":
        st.info("That is not a valid link.")
        return
    show_verdict(PHISHING if link["alarm"] else CLEAR, "This is an estimate from the address alone. The link was not opened.")
    show_link(link)
    if link["status"] != "checked":
        return
    row = feature_table([url])
    steps = explain(tree, row)
    if (steps[-1][4] >= tree.alarm_level) != link["alarm"]:
        st.warning("The readable tree disagrees with this verdict, so its steps below do not explain it.")
    with st.expander("How the decision tree judges this link"):
        st.table(
            [
                {"Feature": name, "Value": f"{value:g}", "Answer": answer, "Score": f"{before:.0%} → {after:.0%}"}
                for name, value, answer, before, after in steps
            ]
        )


st.set_page_config(page_title="Phishing detector", page_icon="🎣")
st.title("Phishing detector")
st.write("Checks an email's wording, known phishing indicators and links, and shows why. Links are never opened.")
st.caption("If you opened this page on a website, your text is sent to its server. Do not paste private emails there.")
try:
    saved_models, url_tree = models()
except FileNotFoundError as error:
    st.error(str(error))
    st.stop()
email, link = st.tabs(["Email", "Link"])
with email:
    email_tab(saved_models)
with link:
    link_tab(saved_models, url_tree)
st.divider()
st.caption(
    "A learning project trained on public data: emails from 2022 or earlier, and links up to December 2026. "
    "It makes mistakes, so do not rely on it for protection."
)
