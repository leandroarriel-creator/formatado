/**
 * Ponto de entrada do servidor Express.
 * Carrega variáveis de ambiente, configura middlewares e rotas.
 */
import 'dotenv/config';
import express from 'express';
import cors from 'cors';
import morgan from 'morgan';
import csvRoutes from './routes/csv.js';

const app = express();
const PORT = process.env.PORT || 3001;

// ── CORS ─────────────────────────────────────────────────────
// CLIENT_ORIGIN pode ser uma URL única ou lista separada por vírgula
// Ex: "https://meuapp.vercel.app,https://meuapp.com"
// Se não definida, libera tudo (útil em desenvolvimento).
const allowedOrigins = process.env.CLIENT_ORIGIN
  ? process.env.CLIENT_ORIGIN.split(',').map((o) => o.trim())
  : ['*'];

const corsOptions = {
  origin: (origin, callback) => {
    // Permite requisições sem origin (curl, Postman, SSR) ou wildcard
    if (!origin || allowedOrigins.includes('*') || allowedOrigins.includes(origin)) {
      callback(null, true);
    } else {
      callback(new Error(`CORS: origem não permitida — ${origin}`));
    }
  },
  methods: ['GET', 'POST', 'OPTIONS'],
  allowedHeaders: ['Content-Type'],
};

// ── Middlewares ──────────────────────────────────────────────
app.use(cors(corsOptions));
app.options('*', cors(corsOptions)); // pré-flight
app.use(express.json({ limit: '2mb' }));
app.use(morgan('dev')); // log simples de requisições

// ── Rotas ────────────────────────────────────────────────────
app.use('/api', csvRoutes);

// ── Rota de saúde ────────────────────────────────────────────
app.get('/health', (_req, res) => res.json({ status: 'ok' }));

// ── Tratamento global de erros ───────────────────────────────
app.use((err, _req, res, _next) => {
  console.error('[ERROR]', err.message);
  res.status(500).json({ error: 'Erro interno no servidor.' });
});

app.listen(PORT, () => {
  console.log(`[SERVER] Rodando em http://localhost:${PORT}`);
});
