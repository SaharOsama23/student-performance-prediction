"""Streamlit demo for the Student Performance Prediction models.

Run:  streamlit run app.py
"""
import json

import pandas as pd
import plotly.express as px
import streamlit as st

from common import LEVELS, NUM_COLS, REPORT_DIR, YES_NO_COLS, load_clean_data
from predictor import predict_level

st.set_page_config(page_title="Student Performance Predictor", page_icon="🎓", layout="wide")

LEVEL_COLORS = {"Low": "#d9534f", "Medium": "#f0ad4e", "High": "#2e9e5b"}
LEVEL_TEXT = {
    "Low": "Final grade likely below 10 (at risk of failing)",
    "Medium": "Final grade likely between 10 and 14 (passing)",
    "High": "Final grade likely 15 or above (strong result)",
}
EDU = {0: "None", 1: "Primary (4th grade)", 2: "5th - 9th grade", 3: "Secondary", 4: "Higher education"}
STUDY = {1: "Less than 2 hours", 2: "2 to 5 hours", 3: "5 to 10 hours", 4: "More than 10 hours"}
TRAVEL = {1: "Under 15 min", 2: "15 - 30 min", 3: "30 min - 1 hour", 4: "Over 1 hour"}

st.markdown(
    """
    <style>
    .result-card {padding: 1.1rem 1.3rem; border-radius: 12px; color: white; margin-bottom: .5rem;}
    .result-card h2 {margin: 0; color: white;}
    .result-card p {margin: .2rem 0 0 0; opacity: .95;}
    div[data-testid="stMetric"] {background: #f5f7fa; padding: .7rem 1rem; border-radius: 10px;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def get_data():
    return load_clean_data()


@st.cache_data
def get_metrics():
    path = REPORT_DIR / "metrics.json"
    if not path.exists():
        return None
    with open(path) as f:
        return json.load(f)


def spot_risk_factors(s, use_grades):
    """Simple rule-based hints, only to point at things worth a conversation."""
    notes = []
    if s["failures"] > 0:
        notes.append(f"Has {s['failures']} past class failure(s), the strongest background signal in this data.")
    if s["absences"] >= 10:
        notes.append(f"{s['absences']} absences is quite high.")
    if s["studytime"] == 1:
        notes.append("Studies less than 2 hours a week.")
    if s["higher"] == "no":
        notes.append("Does not plan to continue to higher education.")
    if s["Walc"] >= 4 or s["Dalc"] >= 3:
        notes.append("High alcohol consumption reported.")
    if s["goout"] >= 4 and s["studytime"] <= 2:
        notes.append("Goes out a lot while studying little.")
    if use_grades and s["G2"] < s["G1"] - 2:
        notes.append("Grade dropped noticeably between the first and second term.")
    return notes


# ---------------------------------------------------------------- Predict page
def page_predict():
    st.title("🎓 Student Performance Predictor")
    st.write("Fill in the student's information and the models estimate the final performance level.")

    mode = st.radio(
        "Prediction mode",
        ["Full (uses first and second term grades)", "Early warning (background information only)"],
        horizontal=True,
        help="The full mode is much more accurate, but it can only be used after two terms. "
             "Early warning works at the start of the year.",
    )
    use_grades = mode.startswith("Full")

    with st.form("student_form"):
        t1, t2, t3, t4 = st.tabs(["Academic", "Family", "Lifestyle", "Support & Background"])

        with t1:
            c1, c2, c3 = st.columns(3)
            subject = c1.selectbox("Subject", ["Math", "Portuguese"])
            school = c2.selectbox("School", ["GP", "MS"], help="GP = Gabriel Pereira, MS = Mousinho da Silveira")
            age = c3.slider("Age", 15, 22, 17)
            studytime = c1.selectbox("Weekly study time", list(STUDY), format_func=STUDY.get, index=1)
            failures = c2.selectbox("Past class failures", [0, 1, 2, 3], index=0)
            absences = c3.number_input("School absences", 0, 93, 3)
            if use_grades:
                g1 = c1.slider("First term grade (G1)", 0, 20, 11)
                g2 = c2.slider("Second term grade (G2)", 0, 20, 11)
            else:
                g1, g2 = 11, 11
            higher = c3.selectbox("Wants higher education", ["yes", "no"])

        with t2:
            c1, c2, c3 = st.columns(3)
            sex = c1.selectbox("Sex", ["F", "M"])
            address = c2.selectbox("Home area", ["U", "R"], format_func={"U": "Urban", "R": "Rural"}.get)
            famsize = c3.selectbox("Family size", ["GT3", "LE3"], format_func={"GT3": "More than 3", "LE3": "3 or fewer"}.get)
            Pstatus = c1.selectbox("Parents live", ["T", "A"], format_func={"T": "Together", "A": "Apart"}.get)
            Medu = c2.selectbox("Mother's education", list(EDU), format_func=EDU.get, index=3)
            Fedu = c3.selectbox("Father's education", list(EDU), format_func=EDU.get, index=2)
            jobs = ["teacher", "health", "services", "at_home", "other"]
            Mjob = c1.selectbox("Mother's job", jobs, index=4)
            Fjob = c2.selectbox("Father's job", jobs, index=4)
            guardian = c3.selectbox("Guardian", ["mother", "father", "other"])

        with t3:
            c1, c2, c3 = st.columns(3)
            famrel = c1.slider("Family relationship quality", 1, 5, 4)
            freetime = c2.slider("Free time after school", 1, 5, 3)
            goout = c3.slider("Going out with friends", 1, 5, 3)
            Dalc = c1.slider("Workday alcohol use", 1, 5, 1)
            Walc = c2.slider("Weekend alcohol use", 1, 5, 2)
            health = c3.slider("Health status", 1, 5, 4)

        with t4:
            c1, c2, c3 = st.columns(3)
            reason = c1.selectbox("Reason for choosing the school", ["course", "home", "reputation", "other"])
            traveltime = c2.selectbox("Travel time to school", list(TRAVEL), format_func=TRAVEL.get)
            schoolsup = c3.selectbox("Extra school support", ["no", "yes"])
            famsup = c1.selectbox("Family educational support", ["yes", "no"])
            paid = c2.selectbox("Paid extra classes", ["no", "yes"])
            activities = c3.selectbox("Extra-curricular activities", ["no", "yes"])
            nursery = c1.selectbox("Attended nursery", ["yes", "no"])
            internet = c2.selectbox("Internet at home", ["yes", "no"])
            romantic = c3.selectbox("In a relationship", ["no", "yes"])

        submitted = st.form_submit_button("Predict performance", type="primary", width="stretch")

    if not submitted:
        st.info("Fill the form and press **Predict performance**.")
        return

    student = {
        "subject": subject, "school": school, "sex": sex, "age": age, "address": address,
        "famsize": famsize, "Pstatus": Pstatus, "Medu": Medu, "Fedu": Fedu, "Mjob": Mjob,
        "Fjob": Fjob, "reason": reason, "guardian": guardian, "traveltime": traveltime,
        "studytime": studytime, "failures": failures, "schoolsup": schoolsup, "famsup": famsup,
        "paid": paid, "activities": activities, "nursery": nursery, "higher": higher,
        "internet": internet, "romantic": romantic, "famrel": famrel, "freetime": freetime,
        "goout": goout, "Dalc": Dalc, "Walc": Walc, "health": health, "absences": absences,
        "G1": g1, "G2": g2,
    }

    rf = predict_level(student, "random_forest", use_grades)
    dt = predict_level(student, "decision_tree", use_grades)

    st.divider()
    left, right = st.columns([1, 1])
    with left:
        color = LEVEL_COLORS[rf["level"]]
        st.markdown(
            f"""<div class="result-card" style="background:{color}">
                <p>Random Forest prediction</p>
                <h2>{rf['level']} performance</h2>
                <p>{LEVEL_TEXT[rf['level']]}</p></div>""",
            unsafe_allow_html=True,
        )
        m1, m2 = st.columns(2)
        m1.metric("Random Forest confidence", f"{max(rf['probabilities'].values()):.0%}")
        m2.metric(f"Decision Tree says", dt["level"], f"{max(dt['probabilities'].values()):.0%} confidence", delta_color="off")
        if rf["level"] != dt["level"]:
            st.caption("The two models disagree, so treat this as a borderline case.")

    with right:
        prob_df = pd.DataFrame({
            "Level": LEVELS * 2,
            "Probability": [rf["probabilities"][l] for l in LEVELS] + [dt["probabilities"][l] for l in LEVELS],
            "Model": ["Random Forest"] * 3 + ["Decision Tree"] * 3,
        })
        fig = px.bar(prob_df, x="Level", y="Probability", color="Model", barmode="group",
                     color_discrete_sequence=["#3b6ea5", "#9aa5b1"], range_y=[0, 1])
        fig.update_layout(height=300, margin=dict(l=10, r=10, t=30, b=10), yaxis_tickformat=".0%",
                          title="Probability of each level")
        st.plotly_chart(fig, width="stretch")

    notes = spot_risk_factors(student, use_grades)
    if notes:
        st.subheader("Worth a closer look")
        for n in notes:
            st.write("•", n)
    if not use_grades:
        st.caption("Early warning mode is less accurate (about 60% on the test set), "
                   "so use it as a hint to start a conversation, not as a verdict.")


# ------------------------------------------------------------------ Data page
def page_data():
    st.title("📊 Data Explorer")
    st.caption("Student Performance dataset, UCI Machine Learning Repository (Cortez & Silva, 2008)")
    df = get_data()

    subject = st.selectbox("Subject", ["All", "Math", "Portuguese"])
    view = df if subject == "All" else df[df["subject"] == subject]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Students (rows)", len(view))
    c2.metric("Average final grade", f"{view['G3'].mean():.1f} / 20")
    c3.metric("Pass rate (G3 ≥ 10)", f"{(view['G3'] >= 10).mean():.0%}")
    c4.metric("Average absences", f"{view['absences'].mean():.1f}")

    a, b = st.columns(2)
    counts = view["level"].value_counts().reindex(LEVELS).reset_index()
    counts.columns = ["Level", "Students"]
    a.plotly_chart(px.bar(counts, x="Level", y="Students", color="Level", color_discrete_map=LEVEL_COLORS,
                          title="Performance levels").update_layout(showlegend=False, height=340),
                   width="stretch")
    b.plotly_chart(px.histogram(view, x="G3", nbins=21, color_discrete_sequence=["#3b6ea5"],
                                title="Distribution of the final grade (G3)").update_layout(height=340),
                   width="stretch")

    feature = st.selectbox("Compare the final grade against",
                           ["studytime", "failures", "higher", "Medu", "Fedu", "goout", "Walc", "health", "internet"])
    st.plotly_chart(px.box(view, x=feature, y="G3", color_discrete_sequence=["#3b6ea5"],
                           title=f"G3 by {feature}").update_layout(height=380),
                    width="stretch")

    st.plotly_chart(px.scatter(view, x="absences", y="G3", color="level", color_discrete_map=LEVEL_COLORS,
                               opacity=0.6, title="Absences vs final grade").update_layout(height=380),
                    width="stretch")

    corr = view[NUM_COLS + YES_NO_COLS + ["G1", "G2", "G3"]].corr()["G3"].drop("G3").sort_values()
    corr_df = corr.reset_index()
    corr_df.columns = ["Feature", "Correlation with G3"]
    st.plotly_chart(px.bar(corr_df, x="Correlation with G3", y="Feature", orientation="h",
                           color="Correlation with G3", color_continuous_scale="RdBu",
                           range_color=[-1, 1], title="Correlation with the final grade")
                    .update_layout(height=650), width="stretch")

    with st.expander("Show the cleaned data"):
        st.dataframe(view.drop(columns=["student_key"]), width="stretch")
        st.download_button("Download as CSV", view.drop(columns=["student_key"]).to_csv(index=False),
                           "student_performance_clean.csv", "text/csv")


# ------------------------------------------------------------- Performance page
def page_models():
    st.title("📈 Model Performance")
    metrics = get_metrics()
    if metrics is None:
        st.error("reports/metrics.json not found. Run `python train.py` first.")
        return
    results = metrics["results"]
    st.write(f"Models were trained on **{metrics['train_rows']}** rows and evaluated on **{metrics['test_rows']}** "
             "rows the models never saw. The split is grouped by student, so the same student "
             "is never in both sets.")

    mode = st.radio("Feature set", ["with_grades", "no_grades"], horizontal=True,
                    format_func=lambda x: "With G1 & G2 (full)" if x == "with_grades" else "Without G1 & G2 (early warning)")

    rows = []
    for name in ["decision_tree", "random_forest"]:
        r = results[f"{name}__{mode}"]
        rows.append({"Model": name.replace("_", " ").title(), "Accuracy": r["accuracy"],
                     "Precision": r["precision_weighted"], "Recall": r["recall_weighted"],
                     "F1-Score": r["f1_weighted"], "Macro F1": r["f1_macro"]})
    table = pd.DataFrame(rows).set_index("Model")
    st.dataframe(table.style.format("{:.1%}"), width="stretch")
    st.caption("Precision, Recall and F1-Score are weighted averages over the three classes. "
               "Macro F1 treats all classes equally.")

    cols = st.columns(2)
    for col, name in zip(cols, ["decision_tree", "random_forest"]):
        r = results[f"{name}__{mode}"]
        cm = pd.DataFrame(r["confusion_matrix"], index=LEVELS, columns=LEVELS)
        fig = px.imshow(cm, text_auto=True, color_continuous_scale="Blues", aspect="equal",
                        labels=dict(x="Predicted", y="Actual", color="Students"),
                        title=name.replace("_", " ").title())
        fig.update_layout(height=380, coloraxis_showscale=False)
        col.plotly_chart(fig, width="stretch")

    st.subheader("Per-class results (Random Forest)")
    pc = results[f"random_forest__{mode}"]["per_class"]
    pc_df = pd.DataFrame({lvl: {"Precision": pc[lvl]["precision"], "Recall": pc[lvl]["recall"],
                                "F1-Score": pc[lvl]["f1-score"], "Support": int(pc[lvl]["support"])}
                          for lvl in LEVELS}).T
    st.dataframe(pc_df.style.format({"Precision": "{:.1%}", "Recall": "{:.1%}", "F1-Score": "{:.1%}"}),
                 width="stretch")

    st.subheader("What the Random Forest relies on")
    imp = pd.read_csv(REPORT_DIR / f"importance_random_forest__{mode}.csv", index_col=0)["importance"].head(12)
    imp_df = imp[::-1].reset_index()
    imp_df.columns = ["Feature", "Importance"]
    st.plotly_chart(px.bar(imp_df, x="Importance", y="Feature", orientation="h",
                           color_discrete_sequence=["#3b6ea5"]).update_layout(height=420),
                    width="stretch")

    if mode == "with_grades":
        st.info("G2 and G1 dominate because the final grade is strongly tied to the earlier grades "
                "(correlation 0.91 and 0.81). That is why the early-warning models, which do not use them, "
                "are also provided.")


# --------------------------------------------------------------------- Router
page = st.sidebar.radio("Navigation", ["Predict", "Data Explorer", "Model Performance"])
st.sidebar.divider()
st.sidebar.caption(
    "Data: Cortez, P. (2008). Student Performance. UCI Machine Learning Repository. "
    "https://doi.org/10.24432/C5TG7T (CC BY 4.0)"
)

if page == "Predict":
    page_predict()
elif page == "Data Explorer":
    page_data()
else:
    page_models()
