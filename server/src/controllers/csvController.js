/**
 * Processa o texto e gera o conteúdo CSV para Anki.
 *
 * Modos:
 *   - automatic : detecta padrões "Pergunta: ... Resposta: ..."
 *   - manual    : cada parágrafo não-vazio vira a frente; verso fica vazio
 *
 * Extras suportados:
 *   - delimiter : ';' (padrão) ou ','
 *   - tag       : string de tag adicionada como terceira coluna
 */

/**
 * Sanitiza um campo para uso seguro dentro de CSV.
 * Remove quebras de linha internas e escapa aspas duplas.
 * @param {string} value
 * @returns {string}
 */
function sanitizeField(value) {
  const cleaned = String(value ?? '')
    .replace(/\r?\n/g, ' ')   // quebras internas → espaço
    .replace(/"/g, '""')      // escapa aspas duplas (RFC 4180)
    .trim();

  // Envolve em aspas se contém o delimitador, espaços ou aspas
  return cleaned;
}

/**
 * Converte um array de objetos { front, back, tag? } em string CSV.
 * @param {Array<{front: string, back: string, tag?: string}>} cards
 * @param {string} delimiter
 * @returns {string}
 */
function buildCsv(cards, delimiter) {
  return cards
    .map(({ front, back, tag }) => {
      const parts = [sanitizeField(front), sanitizeField(back)];
      if (tag !== undefined && tag !== null) {
        parts.push(sanitizeField(tag));
      }
      return parts.join(delimiter);
    })
    .join('\n');
}

/**
 * Modo automático: detecta pares "Pergunta: ... Resposta: ..."
 * Aceita variações: Pergunta/Resposta, P:/R:, Q:/A:, Front:/Back:
 *
 * Estratégia: divide o texto em blocos separados por linhas em branco,
 * e dentro de cada bloco procura as marcações de frente e verso.
 * @param {string} text
 * @returns {Array<{front: string, back: string}>}
 */
function parseAutomatic(text) {
  const cards = [];

  // Divide por blocos separados por linha em branco
  const blocks = text.split(/\n{2,}/);

  for (const block of blocks) {
    const trimmed = block.trim();
    if (!trimmed) continue;

    // Tenta encontrar "Pergunta: ..." e "Resposta: ..." dentro do bloco
    const frontMatch = trimmed.match(
      /(?:^|\n)[ \t]*(?:pergunta|p|question|q|front|frente)\s*:\s*(.*?)(?=\n[ \t]*(?:resposta|r|answer|a|back|verso)\s*:|$)/is
    );
    const backMatch = trimmed.match(
      /(?:^|\n)[ \t]*(?:resposta|r|answer|a|back|verso)\s*:\s*([\s\S]+?)$/is
    );

    if (frontMatch || backMatch) {
      cards.push({
        front: frontMatch ? frontMatch[1].trim() : trimmed,
        back: backMatch ? backMatch[1].trim() : '',
      });
    } else {
      // Bloco sem marcadores: trata como frente (fallback manual)
      cards.push({ front: trimmed, back: '' });
    }
  }

  return cards.filter((c) => c.front || c.back);
}

/**
 * Modo manual: cada parágrafo não-vazio → frente; verso vazio.
 * @param {string} text
 * @returns {Array<{front: string, back: string}>}
 */
function parseManual(text) {
  return text
    .split(/\n{2,}/)                          // divide por linhas em branco
    .map((paragraph) => paragraph.trim())
    .filter((paragraph) => paragraph.length > 0)
    .map((paragraph) => ({ front: paragraph, back: '' }));
}

/**
 * Controller principal: valida entrada, processa texto e retorna CSV.
 */
export function generateCsv(req, res, next) {
  try {
    const { text, mode = 'manual', delimiter = ';', tag = '' } = req.body;

    // ── Validação ─────────────────────────────────────────────
    if (!text || typeof text !== 'string') {
      return res.status(400).json({ error: 'O campo "text" é obrigatório e deve ser uma string.' });
    }

    const trimmedText = text.trim();
    if (trimmedText.length === 0) {
      return res.status(400).json({ error: 'O texto não pode estar vazio.' });
    }

    if (!['automatic', 'manual'].includes(mode)) {
      return res.status(400).json({ error: 'O campo "mode" deve ser "automatic" ou "manual".' });
    }

    const allowedDelimiters = [';', ','];
    const chosenDelimiter = allowedDelimiters.includes(delimiter) ? delimiter : ';';

    // ── Processamento ────────────────────────────────────────
    const cards = mode === 'automatic'
      ? parseAutomatic(trimmedText)
      : parseManual(trimmedText);

    if (cards.length === 0) {
      return res.status(422).json({ error: 'Nenhum flashcard pôde ser gerado a partir do texto fornecido.' });
    }

    // Injeta tag em cada card se fornecida
    const cardsWithTag = cards.map((c) => ({
      ...c,
      tag: tag.trim() || undefined,
    }));

    const csvContent = buildCsv(cardsWithTag, chosenDelimiter);

    console.log(`[CSV] Gerados ${cards.length} flashcard(s) | modo=${mode} | delimiter=${chosenDelimiter}`);

    // ── Resposta como download ───────────────────────────────
    res.setHeader('Content-Type', 'text/csv; charset=utf-8');
    res.setHeader('Content-Disposition', 'attachment; filename="flashcards.csv"');
    res.send('\uFEFF' + csvContent); // BOM para garantir UTF-8 no Excel/Anki

  } catch (err) {
    next(err);
  }
}
