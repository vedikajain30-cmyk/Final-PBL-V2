import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from mlxtend.frequent_patterns import apriori, association_rules
from mlxtend.preprocessing import TransactionEncoder
from data_utils import get_basket_transactions


def transactions_to_df(transactions):
    te = TransactionEncoder()
    te_array = te.fit_transform(transactions)
    return pd.DataFrame(te_array, columns=te.columns_)


@st.cache_data
def run_arm(df_raw_tuple, col, min_support, min_confidence, min_lift):
    df_raw = pd.DataFrame(df_raw_tuple[1], columns=df_raw_tuple[0])
    transactions = get_basket_transactions(df_raw, col)
    if len(transactions) < 10:
        return pd.DataFrame(), pd.DataFrame()
    basket_df = transactions_to_df(transactions)
    try:
        freq = apriori(basket_df, min_support=min_support, use_colnames=True)
        if freq.empty:
            return freq, pd.DataFrame()
        rules = association_rules(freq, metric='lift', min_threshold=min_lift)
        rules = rules[rules['confidence'] >= min_confidence]
        rules = rules.sort_values('lift', ascending=False).reset_index(drop=True)
        rules['antecedents'] = rules['antecedents'].apply(lambda x: ', '.join(list(x)))
        rules['consequents'] = rules['consequents'].apply(lambda x: ', '.join(list(x)))
        rules['support'] = rules['support'].round(4)
        rules['confidence'] = rules['confidence'].round(4)
        rules['lift'] = rules['lift'].round(4)
        return freq, rules
    except Exception:
        return pd.DataFrame(), pd.DataFrame()


def render(df_raw, df_enc):
    st.markdown("## Product Association Intelligence")
    st.markdown("*Apriori algorithm — what customers buy together, and what to bundle/stock together*")

    col_ctrl1, col_ctrl2, col_ctrl3 = st.columns(3)
    with col_ctrl1:
        min_support = st.slider("Min Support", 0.02, 0.30, 0.05, 0.01)
    with col_ctrl2:
        min_confidence = st.slider("Min Confidence", 0.20, 0.90, 0.40, 0.05)
    with col_ctrl3:
        min_lift = st.slider("Min Lift", 1.0, 3.0, 1.2, 0.1)

    st.markdown("---")

    raw_tuple = (tuple(df_raw.columns), df_raw.values)
    freq_items, rules = run_arm(raw_tuple, 'q16_categories_bought', min_support, min_confidence, min_lift)

    if not rules.empty:
        # ── Bundle Builder ──
        st.markdown("### 🛍️ Bundle Builder")
        st.markdown("*Pick a seed product to see the best bundle partners and a ready WhatsApp offer*")
        all_products = sorted(set(list(rules['antecedents']) + list(rules['consequents'])))
        seed = st.selectbox("Choose a seed product", all_products)
        seed_rules = rules[rules['antecedents'].str.contains(seed, case=False, na=False)]
        seed_rules = seed_rules.sort_values('lift', ascending=False).head(3)

        if not seed_rules.empty:
            bundle_cols = st.columns(len(seed_rules))
            for i, (_, row) in enumerate(seed_rules.iterrows()):
                with bundle_cols[i]:
                    with st.container(border=True):
                        st.markdown(f"**Bundle #{i+1}**")
                        st.markdown(f"🛒 **{seed}** + **{row['consequents']}**")
                        st.markdown(f"- Confidence: **{row['confidence']:.0%}**")
                        st.markdown(f"- Lift: **{row['lift']:.1f}x**")
                        wa_text = (f"🛒 Special Bundle Offer!\n"
                                   f"Buy {seed} + {row['consequents']} together\n"
                                   f"and save extra! Ask at your local kirana store. 🏪")
                        st.text_area("WhatsApp offer text", wa_text, height=100, key=f"wa_{i}")
        else:
            st.info(f"No bundle rules found for '{seed}'. Try lowering the Min Lift slider.")

        st.markdown("---")

    tab1, tab2, tab3 = st.tabs(["Category Co-Purchase", "Same-Trip Basket", "Bundle Preferences"])
    datasets = {
        "Category Co-Purchase": ('q16_categories_bought', 'What product categories are bought together?'),
        "Same-Trip Basket": ('q17_same_trip_items', 'What items are picked up alongside grocery staples?'),
        "Bundle Preferences": ('q18_bundle_interest', 'Which bundle combinations are co-preferred?'),
    }
    for tab, (tab_name, (col, description)) in zip([tab1, tab2, tab3], datasets.items()):
        with tab:
            st.markdown(f"*{description}*")
            _, tab_rules = run_arm(raw_tuple, col, min_support, min_confidence, min_lift)
            if tab_rules.empty:
                st.warning("No rules found. Try lowering min support or min confidence.")
                continue

            m1, m2, m3, m4 = st.columns(4)
            with m1: st.metric("Rules Found", len(tab_rules))
            with m2: st.metric("Max Lift", f"{tab_rules['lift'].max():.2f}")
            with m3: st.metric("Max Confidence", f"{tab_rules['confidence'].max():.2f}")

            display_rules = tab_rules[['antecedents', 'consequents', 'support', 'confidence', 'lift']].head(20).copy()
            display_rules.columns = ['If customer buys...', 'They also buy...', 'Support', 'Confidence', 'Lift']
            display_rules['Confidence'] = display_rules['Confidence'].apply(lambda x: f"{x:.1%}")
            display_rules['Lift'] = display_rules['Lift'].apply(lambda x: f"{x:.2f}x")
            display_rules['Support'] = display_rules['Support'].apply(lambda x: f"{x:.1%}")
            st.dataframe(display_rules, use_container_width=True, hide_index=True)

            csv = tab_rules.to_csv(index=False).encode('utf-8')
            st.download_button(f"⬇️ Download {tab_name} rules", csv,
                               file_name=f"rules_{col}.csv", mime="text/csv", key=f"dl_{col}")

            col_a, col_b = st.columns(2)
            with col_a:
                fig_scatter = px.scatter(tab_rules.head(50), x='support', y='confidence',
                                         size='lift', color='lift',
                                         color_continuous_scale='YlOrRd',
                                         hover_data=['antecedents', 'consequents'],
                                         title='Support vs Confidence (size = Lift)')
                fig_scatter.update_layout(height=340, margin=dict(l=10, r=10, t=40, b=10),
                                           plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
                st.plotly_chart(fig_scatter, use_container_width=True)
            with col_b:
                top_rules = tab_rules.head(10).copy()
                top_rules['Rule'] = top_rules['antecedents'].str[:20] + ' → ' + top_rules['consequents'].str[:20]
                fig_lift = px.bar(top_rules[::-1], x='lift', y='Rule', orientation='h',
                                  color='confidence', color_continuous_scale='Blues',
                                  title='Top 10 Rules by Lift')
                fig_lift.update_layout(height=340, margin=dict(l=10, r=10, t=40, b=10),
                                       plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
                st.plotly_chart(fig_lift, use_container_width=True)

            st.markdown("#### Shop Owner Recommendations")
            for _, row in tab_rules.head(3).iterrows():
                st.success(
                    f"**Stock together:** {row['antecedents']} + {row['consequents']} "
                    f"— {row['confidence']:.0%} of buyers take both (Lift: {row['lift']:.1f}x). Bundle offer recommended."
                )
