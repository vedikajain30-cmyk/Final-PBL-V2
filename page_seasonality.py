import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

CATEGORIES = ['Grocery', 'Agri', 'Personal', 'Puja', 'Mobile', 'Snacks', 'Medicines', 'Household']

MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
          'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

FESTIVAL_MARKERS = {
    'Makar Sankranti': 1, 'Holi': 3, 'Ram Navami': 4,
    'Eid': 4, 'Dussehra': 10, 'Diwali': 11, 'Christmas': 12,
    'Harvest (Rabi)': 4, 'Harvest (Kharif)': 10,
}

# Seasonal multipliers per category per month (index = month 1-12)
SEASONAL_PROFILE = {
    'Grocery':    [1.0, 1.0, 1.1, 1.1, 1.2, 1.2, 1.1, 1.0, 1.0, 1.2, 1.4, 1.3],
    'Agri':       [0.6, 0.7, 1.4, 1.5, 1.2, 0.9, 0.8, 1.3, 1.5, 1.4, 0.7, 0.6],
    'Personal':   [1.0, 1.0, 1.1, 1.2, 1.3, 1.2, 1.0, 1.0, 1.0, 1.1, 1.2, 1.2],
    'Puja':       [1.3, 0.9, 1.2, 1.1, 0.8, 0.9, 1.0, 1.2, 1.1, 1.5, 1.8, 1.4],
    'Mobile':     [1.0, 1.0, 1.0, 1.0, 1.1, 1.0, 1.1, 1.0, 1.1, 1.2, 1.4, 1.5],
    'Snacks':     [1.0, 1.0, 1.2, 1.0, 1.1, 1.0, 1.0, 1.0, 1.0, 1.2, 1.5, 1.3],
    'Medicines':  [1.2, 1.1, 1.0, 1.1, 1.3, 1.2, 1.3, 1.3, 1.1, 1.0, 1.0, 1.1],
    'Household':  [1.1, 1.0, 1.2, 1.1, 1.0, 1.0, 1.0, 1.0, 1.0, 1.1, 1.3, 1.2],
}


def render(df_raw, df_enc):
    st.markdown("## 📅 Seasonality & Demand Calendar")
    st.markdown("*When to stock what — demand intensity by category across the year*")

    if len(df_raw) == 0:
        st.warning("No data for current filters.")
        return

    # Income pattern breakdown
    income_pattern = df_raw['q6_income_pattern'].value_counts(normalize=True)
    seasonal_pct = income_pattern.get('Mostly seasonal/harvest-based', 0) * 100
    steady_pct = income_pattern.get('Steady monthly', 0) * 100

    st.info(
        f"💡 **Income pattern in this view:** {steady_pct:.0f}% steady monthly income · "
        f"{seasonal_pct:.0f}% seasonal/harvest-based. "
        f"High seasonal share means demand spikes around Rabi (Apr) and Kharif (Oct) harvest seasons."
    )

    # Category base penetration from actual data
    total = len(df_raw)
    base_penetration = {}
    for cat in CATEGORIES:
        cnt = df_raw['q16_categories_bought'].fillna('').str.contains(cat, case=False).sum()
        base_penetration[cat] = cnt / total if total > 0 else 0.5

    # Build demand matrix: categories × months
    demand_matrix = []
    for cat in CATEGORIES:
        seasonal = SEASONAL_PROFILE.get(cat, [1.0] * 12)
        # Boost harvest months for seasonal-income customers
        if cat == 'Agri':
            seasonal = [s * (1 + seasonal_pct / 200) for s in seasonal]
        row = [round(base_penetration.get(cat, 0.5) * s * 100, 1) for s in seasonal]
        demand_matrix.append(row)

    demand_df = pd.DataFrame(demand_matrix, index=CATEGORIES, columns=MONTHS)

    # ── Heatmap ──
    st.markdown("### Monthly Demand Heatmap — Category × Month")
    fig_heat = go.Figure(go.Heatmap(
        z=demand_df.values,
        x=MONTHS,
        y=CATEGORIES,
        colorscale='YlOrRd',
        text=[[f"{v:.0f}%" for v in row] for row in demand_df.values],
        texttemplate='%{text}',
        textfont=dict(size=10),
        colorbar=dict(title='Demand %')
    ))

    # Add festival markers
    for festival, month_idx in FESTIVAL_MARKERS.items():
        fig_heat.add_vline(x=month_idx - 1, line_dash='dash',
                           line_color='#2563eb', line_width=1, opacity=0.5)

    fig_heat.update_layout(
        title='Demand Intensity (%) — darker = higher demand | dashed lines = festivals/harvest',
        height=420, margin=dict(l=10, r=10, t=50, b=10),
        xaxis=dict(side='top'),
        plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)'
    )
    st.plotly_chart(fig_heat, use_container_width=True)

    # ── Festival calendar ──
    st.markdown("### Festival & Harvest Calendar")
    fest_cols = st.columns(4)
    for i, (fest, month) in enumerate(FESTIVAL_MARKERS.items()):
        with fest_cols[i % 4]:
            with st.container(border=True):
                st.markdown(f"**{MONTHS[month-1]}**")
                st.markdown(f"{fest}")

    # ── Category detail view ──
    st.markdown("### Deep-Dive: Category Trend")
    selected_cat = st.selectbox("Select category", CATEGORIES)
    monthly_vals = demand_df.loc[selected_cat].values
    peak_month = MONTHS[int(np.argmax(monthly_vals))]
    low_month = MONTHS[int(np.argmin(monthly_vals))]

    st.info(f"**{selected_cat}** peaks in **{peak_month}** and is lowest in **{low_month}**. "
            f"Stock up 2–3 weeks before peak month.")

    fig_line = go.Figure()
    fig_line.add_trace(go.Scatter(x=MONTHS, y=monthly_vals, mode='lines+markers',
                                   line=dict(color='#2563eb', width=3),
                                   marker=dict(size=8), name=selected_cat))
    fig_line.add_hline(y=float(np.mean(monthly_vals)), line_dash='dash',
                        line_color='#94a3b8', annotation_text='Annual avg')
    # Festival overlays
    for fest, month_idx in FESTIVAL_MARKERS.items():
        fig_line.add_vline(x=MONTHS[month_idx - 1], line_dash='dot',
                           line_color='#d97706', line_width=1, opacity=0.6,
                           annotation_text=fest.split('(')[0].strip(),
                           annotation_position='top right',
                           annotation_font_size=9)
    fig_line.update_layout(title=f'{selected_cat} — Monthly Demand Trend',
                            yaxis_title='Demand %', height=320,
                            margin=dict(l=10, r=10, t=40, b=10),
                            plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
    st.plotly_chart(fig_line, use_container_width=True)

    # ── Income pattern vs udhaar timing ──
    st.markdown("### Income Pattern — Steady vs Seasonal Split")
    col1, col2 = st.columns(2)
    with col1:
        inc_pat = df_raw['q6_income_pattern'].value_counts()
        fig_inc = px.pie(values=inc_pat.values, names=inc_pat.index,
                         title='Income Pattern Distribution',
                         color_discrete_sequence=px.colors.sequential.Blues_r)
        fig_inc.update_layout(height=280, margin=dict(l=10, r=10, t=40, b=10),
                               plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_inc, use_container_width=True)

    with col2:
        udhaar = df_raw['q12_udhaar'].value_counts()
        fig_udh = px.bar(x=udhaar.values, y=udhaar.index, orientation='h',
                          title='Udhaar Pattern (credit timing reflects income cycle)',
                          color=udhaar.values, color_continuous_scale='Oranges')
        fig_udh.update_layout(height=280, margin=dict(l=10, r=10, t=40, b=10),
                               coloraxis_showscale=False,
                               plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_udh, use_container_width=True)

    csv = demand_df.to_csv().encode('utf-8')
    st.download_button("⬇️ Download demand calendar as CSV", csv,
                       file_name="seasonality_calendar.csv", mime="text/csv")
