import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

CATEGORIES = [
    'Grocery & Staples', 'Snacks & Beverages', 'Personal Care/Hygiene',
    'Medicines/OTC', 'Agri Inputs/Seeds', 'Mobile Accessories',
    'Puja/Religious Items', 'Stationery/School', 'Household Cleaning',
    'Clothing/Footwear', 'Animal Feed', 'Seasonal Items'
]

FREQ_DAYS = {
    'Daily': 1, '3-4 times a week': 2, 'Once a week': 7,
    'Once a fortnight': 14, 'Once a month': 30, 'Rarely': 60
}


def get_urgency(score):
    if score >= 0.7:
        return "🔴 High — restock immediately"
    elif score >= 0.4:
        return "🟡 Medium — restock this week"
    else:
        return "🟢 Low — monitor monthly"


def render(df_raw, df_enc):
    st.markdown("## 📦 Weekly Restock Predictor")
    st.markdown("*Which product categories to reorder — ranked by demand urgency for your customer mix*")

    if len(df_raw) == 0:
        st.warning("No data matches current filters.")
        return

    st.info(
        "💡 **How this works:** Purchase frequency + category co-occurrence from your filtered "
        "customer segment are combined into a restock urgency score. Higher score = reorder sooner."
    )

    col1, col2 = st.columns(2)
    with col1:
        selected_city = st.selectbox("Focus city", ["All"] + sorted(df_raw['q3_city'].dropna().unique().tolist()))
    with col2:
        if 'persona_label' in df_raw.columns:
            selected_seg = st.selectbox("Customer segment", ["All"] + sorted(df_raw['persona_label'].dropna().unique().tolist()))
        else:
            selected_seg = "All"

    df_filt = df_raw.copy()
    if selected_city != "All":
        df_filt = df_filt[df_filt['q3_city'] == selected_city]
    if selected_seg != "All" and 'persona_label' in df_filt.columns:
        df_filt = df_filt[df_filt['persona_label'] == selected_seg]

    if len(df_filt) == 0:
        st.warning("No data for this combination.")
        return

    # Compute category demand scores
    total = len(df_filt)
    avg_freq_days = df_filt['q9_shop_frequency'].map(FREQ_DAYS).fillna(7).mean()

    restock_data = []
    for cat in CATEGORIES:
        keyword = cat.split('/')[0].split('&')[0].strip()
        buyers = df_filt['q16_categories_bought'].fillna('').str.contains(keyword, case=False).sum()
        penetration = buyers / total if total > 0 else 0

        # Co-occurrence: how often is this category bought with others
        cat_buyers = df_filt[df_filt['q16_categories_bought'].fillna('').str.contains(keyword, case=False)]
        if len(cat_buyers) > 0:
            other_cats = 0
            for other in CATEGORIES:
                if other != cat:
                    ok = cat_buyers['q16_categories_bought'].fillna('').str.contains(
                        other.split('/')[0].split('&')[0].strip(), case=False).sum()
                    other_cats += ok
            co_occurrence = other_cats / (len(cat_buyers) * len(CATEGORIES))
        else:
            co_occurrence = 0

        freq_score = max(0, 1 - (avg_freq_days / 60))
        urgency_score = round(penetration * 0.5 + co_occurrence * 0.3 + freq_score * 0.2, 3)
        est_weekly_demand = int(penetration * total * (7 / avg_freq_days))

        restock_data.append({
            'Category': cat,
            'Penetration': round(penetration * 100, 1),
            'Co-occurrence Score': round(co_occurrence, 3),
            'Urgency Score': urgency_score,
            'Est. Weekly Demand (units)': max(1, est_weekly_demand),
            'Urgency': get_urgency(urgency_score)
        })

    restock_df = pd.DataFrame(restock_data).sort_values('Urgency Score', ascending=False).reset_index(drop=True)
    restock_df.index += 1

    st.markdown(f"### Restock Priority List — {selected_city} · {selected_seg}")
    st.markdown(f"*Based on {len(df_filt):,} customers · avg shop visit every {avg_freq_days:.0f} days*")

    # ── Top 3 urgent cards ──
    top3 = restock_df.head(3)
    cols = st.columns(3)
    for i, (_, row) in enumerate(top3.iterrows()):
        with cols[i]:
            with st.container(border=True):
                st.markdown(f"**#{i+1} {row['Category']}**")
                st.markdown(f"{row['Urgency']}")
                st.metric("Est. Weekly Demand", f"{row['Est. Weekly Demand (units)']} units")
                st.metric("Customer Penetration", f"{row['Penetration']}%")

    st.markdown("---")

    # ── Full ranked table ──
    st.markdown("### Full Ranked Restock Table")
    display_df = restock_df[['Category', 'Penetration', 'Urgency Score', 'Est. Weekly Demand (units)', 'Urgency']].copy()
    display_df.columns = ['Category', 'Penetration (%)', 'Urgency Score', 'Est. Weekly Demand', 'Action']
    st.dataframe(display_df, use_container_width=True)

    # ── Bar chart ──
    fig = px.bar(restock_df.sort_values('Urgency Score'), x='Urgency Score', y='Category',
                 orientation='h', color='Urgency Score',
                 color_continuous_scale='RdYlGn',
                 title='Category Restock Urgency — Higher = Reorder Sooner')
    fig.update_layout(height=420, margin=dict(l=10, r=10, t=40, b=10),
                      coloraxis_showscale=False,
                      plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
    st.plotly_chart(fig, use_container_width=True)

    csv = restock_df.to_csv(index=False).encode('utf-8')
    st.download_button("⬇️ Download restock list as CSV", csv,
                       file_name="restock_priority.csv", mime="text/csv")
