"""
Formatador para Anki — versão Streamlit
========================================
Converte texto bruto em arquivo .csv compatível com o Anki.

Funcionalidades:
  - Modo automático: detecta pares Pergunta/Resposta
  - Modo manual: cada parágrafo vira a frente do flashcard
  - Delimitador configurável (; ou ,)
  - Tag Anki opcional (3ª coluna)
  - Preview da tabela antes de baixar
  - Download do arquivo flashcards.csv (UTF-8 com BOM)
"""

import re
import io
import streamlit as st

# ── Configuração da página ────────────────────────────────────
st.set_page_config(
    page_title="Formatador para Anki",
    page_icon="🃏",
    layout="centered",
)

# ── Estilo customizado ────────────────────────────────────────
st.markdown(
    """
    <style>
        .block-container { max-width: 820px; padding-top: 2rem; }
        textarea { font-size: 0.95rem !important; }
        .stDownloadButton > button {
            background-color: #4f46e5;
            color: white;
            font-weight: 600;
            border-radius: 8px;
            padding: 0.5rem 1.5rem;
        }
        .stDownloadButton > button:hover { background-color: #4338ca; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ── Lógica de processamento ───────────────────────────────────

def sanitize_field(value: str) -> str:
    """Remove quebras de linha internas e escapa aspas duplas (RFC 4180)."""
    return str(value or "").replace("\r\n", " ").replace("\n", " ").replace('"', '""').strip()


def parse_automatic(text: str) -> list[dict]:
    """
    Detecta pares Pergunta/Resposta dentro de cada bloco separado por
    linha em branco. Aceita: Pergunta/Resposta, P/R, Question/Answer,
    Q/A, Front/Back, Frente/Verso.
    """
    cards = []
    blocks = re.split(r"\n{2,}", text)

    for block in blocks:
        trimmed = block.strip()
        if not trimmed:
            continue

        front_match = re.search(
            r"(?:^|\n)[ \t]*(?:pergunta|p|question|q|front|frente)\s*:\s*(.*?)"
            r"(?=\n[ \t]*(?:resposta|r|answer|a|back|verso)\s*:|$)",
            trimmed, re.IGNORECASE | re.DOTALL,
        )
        back_match = re.search(
            r"(?:^|\n)[ \t]*(?:resposta|r|answer|a|back|verso)\s*:\s*([\s\S]+?)$",
            trimmed, re.IGNORECASE,
        )

        if front_match or back_match:
            cards.append({
                "front": front_match.group(1).strip() if front_match else trimmed,
                "back":  back_match.group(1).strip()  if back_match  else "",
            })
        else:
            cards.append({"front": trimmed, "back": ""})

    return [c for c in cards if c["front"] or c["back"]]


def parse_manual(text: str) -> list[dict]:
    """Cada parágrafo não-vazio → frente; verso vazio."""
    return [
        {"front": p.strip(), "back": ""}
        for p in re.split(r"\n{2,}", text)
        if p.strip()
    ]


def build_csv(cards: list[dict], delimiter: str, tag: str) -> bytes:
    """Monta o conteúdo CSV e retorna bytes UTF-8 com BOM."""
    lines = []
    for card in cards:
        parts = [sanitize_field(card["front"]), sanitize_field(card["back"])]
        if tag.strip():
            parts.append(sanitize_field(tag))
        lines.append(delimiter.join(parts))

    content = "\n".join(lines)
    # UTF-8 com BOM (compatível com Anki e Excel)
    return ("\ufeff" + content).encode("utf-8")


# ── Interface ─────────────────────────────────────────────────

st.title("🃏 Formatador para Anki")
st.caption("Cole seu texto, configure as opções e baixe o CSV pronto para importar.")

st.divider()

# Área de texto
text_input = st.text_area(
    "📋 Texto de entrada",
    height=260,
    placeholder=(
        "Modo automático:\n"
        "Pergunta: O que é osmose?\n"
        "Resposta: Difusão de água através de membrana semipermeável.\n\n"
        "Pergunta: O que é DNA?\n"
        "Resposta: Ácido desoxirribonucleico.\n\n"
        "──────────────────────────────\n"
        "Modo manual: cada bloco separado por linha em branco\n"
        "vira um flashcard com o verso vazio."
    ),
)

# Opções em colunas
col1, col2, col3 = st.columns(3)

with col1:
    mode = st.selectbox(
        "⚙️ Modo",
        options=["manual", "automatic"],
        format_func=lambda x: "Manual (por parágrafo)" if x == "manual" else "Automático (Pergunta/Resposta)",
    )

with col2:
    delimiter_label = st.selectbox(
        "🔀 Delimitador",
        options=[";", ","],
        format_func=lambda x: f"Ponto e vírgula  ( {x} )" if x == ";" else f"Vírgula  ( {x} )",
    )
    delimiter = delimiter_label  # já é o caractere

with col3:
    tag = st.text_input("🏷️ Tag Anki (opcional)", placeholder="ex: Biologia::Célula")

st.divider()

# Processar
cards: list[dict] = []
csv_bytes: bytes | None = None
error_msg: str = ""

if text_input.strip():
    cards = parse_automatic(text_input.strip()) if mode == "automatic" else parse_manual(text_input.strip())
    if cards:
        csv_bytes = build_csv(cards, delimiter, tag)
    else:
        error_msg = "Nenhum flashcard pôde ser gerado. Verifique o formato do texto."
else:
    error_msg = "" if not st.session_state.get("tried") else "Cole algum texto antes de gerar o CSV."

# Botões
btn_col1, btn_col2 = st.columns([1, 2])

with btn_col1:
    show_preview = st.button("👁 Visualizar preview", use_container_width=True)

with btn_col2:
    if csv_bytes:
        st.download_button(
            label=f"⬇ Baixar flashcards.csv  ({len(cards)} card{'s' if len(cards) != 1 else ''})",
            data=csv_bytes,
            file_name="flashcards.csv",
            mime="text/csv",
            use_container_width=True,
        )
    else:
        st.button("⬇ Baixar flashcards.csv", disabled=True, use_container_width=True)

# Erros
if error_msg:
    st.error(error_msg)

# Preview
if show_preview:
    if not text_input.strip():
        st.warning("Cole algum texto primeiro.")
    elif not cards:
        st.warning("Nenhum flashcard detectado no texto.")
    else:
        st.success(f"**{len(cards)} flashcard(s) detectado(s)**")

        import pandas as pd

        df_data = {"#": range(1, len(cards) + 1), "Frente": [], "Verso": []}
        if tag.strip():
            df_data["Tag"] = []

        for card in cards:
            df_data["Frente"].append(card["front"])
            df_data["Verso"].append(card["back"] if card["back"] else "—")
            if tag.strip():
                df_data["Tag"].append(tag)

        df = pd.DataFrame(df_data)
        st.dataframe(df, use_container_width=True, hide_index=True)

        if len(cards) > 50:
            st.caption(f"Mostrando todos os {len(cards)} flashcards.")

st.divider()

# Dica de importação
with st.expander("📥 Como importar no Anki"):
    st.markdown(
        """
        1. Abra o **Anki** → **Arquivo → Importar**
        2. Selecione o arquivo `flashcards.csv`
        3. Configure:
           - **Tipo de nota:** Básico
           - **Separador de campo:** escolha o mesmo delimitador usado aqui
           - **Codificação:** UTF-8
        4. Se usou **Tag**, mapeie a 3ª coluna para o campo *Tags*
        5. Clique em **Importar** ✅
        """
    )
