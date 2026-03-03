/**
 * Rota principal da API de geração de CSV.
 */
import { Router } from 'express';
import { generateCsv } from '../controllers/csvController.js';

const router = Router();

// POST /api/generate-csv
router.post('/generate-csv', generateCsv);

export default router;
