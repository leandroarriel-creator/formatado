"""
Formatador para Anki / AlgoApp — versão Streamlit
===================================================
Converte texto bruto em arquivo .csv (Anki) ou .xml (AlgoApp).

Funcionalidades:
  - Modo automático: detecta pares Pergunta/Resposta
  - Modo manual: cada parágrafo vira a frente do flashcard
  - Modo CSV direto: texto já em formato Frente;Verso
  - Delimitador configurável (; ou ,)
  - Tag opcional
  - Saída: CSV (Anki) ou XML (AlgoApp)
  - Preview da tabela antes de baixar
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


def parse_csv_direct(text: str, delimiter: str) -> list[dict]:
    """
    Modo CSV direto: cada linha já está no formato Frente;Verso (ou Frente,Verso).
    Linhas vazias são ignoradas. Suporta 2 ou 3 colunas (a 3ª é tratada como tag
    interna da linha e sobrescreve o campo de tag global se presente).
    """
    cards = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split(delimiter)
        front = parts[0].strip() if len(parts) > 0 else ""
        back  = parts[1].strip() if len(parts) > 1 else ""
        # 3ª coluna opcional vira tag da linha
        inline_tag = parts[2].strip() if len(parts) > 2 else None
        if front or back:
            cards.append({"front": front, "back": back, "_inline_tag": inline_tag})
    return cards


def detect_format(text: str, delimiter: str) -> str:
    """
    Detecta automaticamente o formato mais provável do texto.
    Retorna 'csv_direct', 'automatic' ou 'manual'.
    """
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if not lines:
        return "manual"

    # Se a maioria das linhas contém o delimitador → CSV direto
    lines_with_delim = sum(1 for l in lines if delimiter in l)
    if lines_with_delim / len(lines) >= 0.7:
        return "csv_direct"

    # Se contém palavras-chave de pergunta/resposta → automático
    kw = re.compile(r"(?:pergunta|resposta|question|answer|front|back|frente|verso)\s*:", re.IGNORECASE)
    if any(kw.search(l) for l in lines):
        return "automatic"

    return "manual"


def build_csv(cards: list[dict], delimiter: str, tag: str) -> bytes:
    """Monta o conteúdo CSV e retorna bytes UTF-8 com BOM."""
    lines = []
    for card in cards:
        parts = [sanitize_field(card["front"]), sanitize_field(card["back"])]
        # Tag inline (modo CSV direto) tem prioridade sobre a tag global
        effective_tag = card.get("_inline_tag") or tag.strip()
        if effective_tag:
            parts.append(sanitize_field(effective_tag))
        lines.append(delimiter.join(parts))

    content = "\n".join(lines)
    # UTF-8 com BOM (compatível com Anki e Excel)
    return ("\ufeff" + content).encode("utf-8")


def escape_xml(value: str) -> str:
    """Escapa caracteres especiais para uso seguro dentro de XML."""
    return (
        str(value or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def build_algoapp_xml(cards: list[dict], deck_name: str, tag: str) -> bytes:
    """
    Gera o XML no formato AlgoApp (.xml).

    Estrutura gerada:
      <deck name="...">
        <fields>
          <text name="Front" sides="11" />
          <text name="Back"  sides="01" />
        </fields>
        <cards>
          <card [tags="..."]>
            <field name="Front">...</field>
            <field name="Back">...</field>
          </card>
          ...
        </cards>
      </deck>
    """
    lines = ['<?xml version="1.0" encoding="UTF-8"?>']
    safe_deck = escape_xml(deck_name.strip() or "Meu Deck")
    lines.append(f'<deck name="{safe_deck}">')

    # Definição dos campos
    lines.append("  <fields>")
    lines.append('    <text name="Front" sides="11" />')
    lines.append('    <text name="Back"  sides="01" />')
    lines.append("  </fields>")

    # Cartões
    lines.append("  <cards>")
    for card in cards:
        effective_tag = card.get("_inline_tag") or tag.strip()
        tag_attr = f' tags="{escape_xml(effective_tag)}"' if effective_tag else ""
        lines.append(f"    <card{tag_attr}>")
        lines.append(f"      <field name=\"Front\">{escape_xml(card['front'])}</field>")
        lines.append(f"      <field name=\"Back\">{escape_xml(card['back'])}</field>")
        lines.append("    </card>")
    lines.append("  </cards>")
    lines.append("</deck>")

    return "\n".join(lines).encode("utf-8")


# ── Interface ─────────────────────────────────────────────────

st.title("🃏 Formatador de Flashcards")
st.caption("Converte texto em CSV (Anki) ou XML (AlgoApp) pronto para importar.")

st.divider()

# Área de texto
text_input = st.text_area(
    "📋 Texto de entrada",
    height=260,
    placeholder=(
        "── CSV direto (detectado automaticamente) ──\n"
        "O que é osmose?;Difusão de água através de membrana.\n"
        "O que é DNA?;Ácido desoxirribonucleico.\n\n"
        "── Modo automático ──\n"
        "Pergunta: O que é osmose?\n"
        "Resposta: Difusão de água.\n\n"
        "── Modo manual ──\n"
        "Cada bloco separado por linha em branco\n"
        "vira um flashcard com o verso vazio."
    ),
)

# Detecção automática de formato ao digitar
auto_detected = ""
if text_input.strip():
    auto_detected = detect_format(text_input.strip(), ";")  # usa ; para detectar (padrão)

# Opções em colunas
col1, col2, col3 = st.columns(3)

with col1:
    mode_options = ["csv_direct", "automatic", "manual"]
    mode_labels  = {
        "csv_direct": "CSV direto (Frente;Verso)",
        "automatic":  "Automático (Pergunta/Resposta)",
        "manual":     "Manual (por parágrafo)",
    }
    # Pré-seleciona o modo detectado automaticamente
    default_index = mode_options.index(auto_detected) if auto_detected in mode_options else 0
    mode = st.selectbox(
        "⚙️ Modo de entrada",
        options=mode_options,
        index=default_index,
        format_func=lambda x: mode_labels[x],
    )
    if auto_detected and auto_detected != mode:
        st.caption(f"💡 Detectado: **{mode_labels[auto_detected]}**")
    elif auto_detected:
        st.caption(f"✅ Formato detectado automaticamente")

with col2:
    output_format = st.selectbox(
        "📤 Formato de saída",
        options=["csv", "xml"],
        format_func=lambda x: "CSV — Anki / Planilha" if x == "csv" else "XML — AlgoApp",
    )

with col3:
    tag = st.text_input("🏷️ Tag (opcional)", placeholder="ex: Biologia::Célula  ou  tag1,tag2")

# Opções extras por formato
if output_format == "csv":
    delimiter = st.select_slider(
        "🔀 Delimitador CSV",
        options=[";", ","],
        value=";",
        format_func=lambda x: f"Ponto e vírgula ( ; )" if x == ";" else "Vírgula ( , )",
    )
else:
    delimiter = ";"  # não usado no XML, mas necessário para o parser CSV direto
    deck_name = st.text_input("📚 Nome do deck (AlgoApp)", value="Meu Deck", placeholder="ex: Biologia - Proteínas")

st.divider()

# Processar
cards: list[dict] = []
csv_bytes: bytes | None = None
xml_bytes: bytes | None = None
error_msg: str = ""

if text_input.strip():
    if mode == "automatic":
        cards = parse_automatic(text_input.strip())
    elif mode == "csv_direct":
        cards = parse_csv_direct(text_input.strip(), delimiter)
    else:
        cards = parse_manual(text_input.strip())

    if cards:
        if output_format == "csv":
            csv_bytes = build_csv(cards, delimiter, tag)
        else:
            _deck = deck_name if "deck_name" in dir() else "Meu Deck"
            xml_bytes = build_algoapp_xml(cards, _deck, tag)
    else:
        error_msg = "Nenhum flashcard pôde ser gerado. Verifique o formato do texto."
else:
    error_msg = "" if not st.session_state.get("tried") else "Cole algum texto antes de gerar."

# Botões
btn_col1, btn_col2 = st.columns([1, 2])

with btn_col1:
    show_preview = st.button("👁 Visualizar preview", use_container_width=True)

with btn_col2:
    if output_format == "csv" and csv_bytes:
        st.download_button(
            label=f"⬇ Baixar flashcards.csv  ({len(cards)} card{'s' if len(cards) != 1 else ''})",
            data=csv_bytes,
            file_name="flashcards.csv",
            mime="text/csv",
            use_container_width=True,
        )
    elif output_format == "xml" and xml_bytes:
        st.download_button(
            label=f"⬇ Baixar deck.xml  ({len(cards)} card{'s' if len(cards) != 1 else ''})",
            data=xml_bytes,
            file_name="deck.xml",
            mime="application/xml",
            use_container_width=True,
        )
    else:
        label = "⬇ Baixar flashcards.csv" if output_format == "csv" else "⬇ Baixar deck.xml"
        st.button(label, disabled=True, use_container_width=True)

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

        df_data = {"#": list(range(1, len(cards) + 1)), "Frente": [], "Verso": [], "Tag": []}

        for card in cards:
            df_data["Frente"].append(card["front"])
            df_data["Verso"].append(card["back"] if card["back"] else "—")
            effective_tag = card.get("_inline_tag") or tag.strip() or "—"
            df_data["Tag"].append(effective_tag)

        df = pd.DataFrame(df_data)
        # Remove coluna Tag se todas forem "—"
        if all(t == "—" for t in df_data["Tag"]):
            df = df.drop(columns=["Tag"])
        st.dataframe(df, use_container_width=True, hide_index=True)

        if len(cards) > 50:
            st.caption(f"Mostrando todos os {len(cards)} flashcards.")

st.divider()

# Dica de importação
with st.expander("📥 Como importar no Anki (CSV)"):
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

with st.expander("📥 Como importar no AlgoApp (XML)"):
    st.markdown(
        """
        1. Gere o arquivo com **Formato de saída → XML — AlgoApp**
        2. Defina o **Nome do deck** antes de baixar
        3. Abra o **AlgoApp** → menu de importação → selecione `deck.xml`
        4. O AlgoApp aceita também um `.zip` contendo o XML — útil para incluir mídias
        5. Os campos gerados são: `Front` (frente) e `Back` (verso), tipo `text`

        > **Dica:** Teste com um deck pequeno primeiro antes de importar centenas de cards.
        """
    )

with st.expander("ℹ️ Sobre os modos de entrada"):
    st.markdown(
        """
        | Modo | Quando usar | Exemplo |
        |------|-------------|---------|
        | **CSV direto** | Linha já tem `Frente;Verso` | `O que é DNA?;Ácido desoxirribonucleico.` |
        | **Automático** | Texto com `Pergunta:` / `Resposta:` | `Pergunta: ...\\nResposta: ...` |
        | **Manual** | Texto corrido sem marcadores | Cada parágrafo → frente; verso vazio |

        > O modo é **detectado automaticamente** ao colar o texto.
        """
    )
