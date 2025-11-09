import streamlit as st
import pandas as pd


@st.cache_data
def load_data(path: str = "Mi Musica.xlsx") -> pd.DataFrame:
    df = pd.read_excel(path)

    # Limpiar espacios raros (incluye los no-break-space del Excel)
    text_cols = ["Artist", "Release", "Ownership", "Tags"]
    for col in text_cols:
        if col in df.columns:
            df[col] = (
                df[col]
                .astype("string")
                .str.replace("\xa0", " ", regex=False)
                .str.strip()
            )

    # Asegurar que Rating es numérico
    if "Rating" in df.columns:
        df["Rating"] = pd.to_numeric(df["Rating"], errors="coerce")

    return df


def main():
    st.set_page_config(
        page_title="Mi Música",
        page_icon="🎵",
        layout="wide",
    )

    st.title("🎵 Mi Música")
    st.caption("Colección personal de música – hecha con Streamlit")

    # Cargar datos
    df = load_data()

    # Sidebar: filtros
    st.sidebar.header("Filtros")

    # Filtro por artista
    artistas = sorted(df["Artist"].dropna().unique().tolist())
    artista_sel = st.sidebar.selectbox(
        "Artista",
        options=["(Todos)"] + artistas,
        index=0,
    )

    # Filtro por rating mínimo
    min_rating = float(df["Rating"].min()) if df["Rating"].notna().any() else 0.5
    max_rating = float(df["Rating"].max()) if df["Rating"].notna().any() else 5.0

    rating_range = st.sidebar.slider(
        "Rango de rating",
        min_value=0.5,
        max_value=5.0,
        value=(min_rating, max_rating),
        step=0.5,
    )

    # Filtro por ownership
    ownership_vals = sorted(df["Ownership"].dropna().unique().tolist())
    ownership_sel = st.sidebar.multiselect(
        "Formato / Ownership",
        options=ownership_vals,
        default=ownership_vals,
    )

    # Búsqueda en tags
    tag_query = st.sidebar.text_input(
        "Buscar en Tags (texto libre)",
        value="",
        help="Ej: 2013, best albums, 200-2009…",
    )

    # Aplicar filtros
    df_filtered = df.copy()

    # Artista
    if artista_sel != "(Todos)":
        df_filtered = df_filtered[df_filtered["Artist"] == artista_sel]

    # Rating
    df_filtered = df_filtered[
        (df_filtered["Rating"].isna())
        | ((df_filtered["Rating"] >= rating_range[0]) & (df_filtered["Rating"] <= rating_range[1]))
    ]

    # Ownership
    if ownership_sel:
        df_filtered = df_filtered[df_filtered["Ownership"].isin(ownership_sel)]

    # Tags: búsqueda por substring
    if tag_query.strip():
        q = tag_query.strip().lower()

        def match_tag(x):
            if pd.isna(x):
                return False
            x_str = str(x).lower()
            return q in x_str

        df_filtered = df_filtered[df_filtered["Tags"].apply(match_tag)]

    # Layout en columnas
    st.subheader("Resumen")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "N° de registros",
            value=len(df_filtered),
        )
    with col2:
        if df_filtered["Rating"].notna().any():
            st.metric(
                "Rating medio",
                value=round(df_filtered["Rating"].mean(), 2),
            )
        else:
            st.metric("Rating medio", value="—")
    with col3:
        st.metric(
            "N° de artistas",
            value=df_filtered["Artist"].nunique(),
        )

    st.markdown("---")

    # Gráfico: distribución de ratings
    if df_filtered["Rating"].notna().any():
        st.subheader("Distribución de ratings")
        rating_counts = (
            df_filtered["Rating"]
            .dropna()
            .value_counts()
            .sort_index()
            .rename_axis("Rating")
            .reset_index(name="Cuenta")
        )
        st.bar_chart(
            rating_counts,
            x="Rating",
            y="Cuenta",
        )

    # Top artistas por número de discos
    st.subheader("Top artistas (por cantidad de releases)")
    top_n = 15
    top_artists = (
        df_filtered.groupby("Artist", dropna=True)["Release"]
        .count()
        .sort_values(ascending=False)
        .head(top_n)
        .rename("Releases")
        .reset_index()
    )

    if not top_artists.empty:
        st.dataframe(
            top_artists,
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No hay datos para mostrar el top de artistas con los filtros actuales.")

    st.markdown("---")

    # Tabla principal
    st.subheader("Catálogo filtrado")

    # Orden por rating desc y luego artista
    if "Rating" in df_filtered.columns:
        df_show = df_filtered.sort_values(
            by=["Rating", "Artist", "Release"],
            ascending=[False, True, True],
            na_position="last",
        )
    else:
        df_show = df_filtered.sort_values(
            by=["Artist", "Release"],
            ascending=[True, True],
        )

    st.dataframe(
        df_show,
        use_container_width=True,
    )

    st.caption(
        "Tip: puedes ordenar las columnas directamente en la tabla, "
        "y combinar filtros en la barra lateral."
    )


if __name__ == "__main__":
    main()
