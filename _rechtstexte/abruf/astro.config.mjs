// Holt Impressum und Datenschutz direkt bei eRecht24 (Paket von Flokani, MIT-Lizenz). Braucht nur ERECHT24_API_KEY.
import { defineConfig } from 'astro/config';
import rechtstexte from '@flokani.digital/erecht24-astro';
export default defineConfig({ integrations: [rechtstexte()] });
