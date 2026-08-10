# Propuesta del Proyecto - Corte 1

## Nombre del Proyecto: Asistente OSINT de Análisis Semántico y Correlación de Casos Criminales

### Descripción General
Esta herramienta impulsada por IA procesará múltiples entradas de texto que contienen narrativas de sucesos relevantes y eventos criminales. El objetivo principal es generar representaciones vectoriales (*embeddings*) de las descripciones textuales y aplicar búsqueda de similitud semántica. Esto permitirá analizar y relacionar casos o noticias criminales entre sí basándose en coincidencias de su narrativa operativa, modus operandi o patrones geográficos/temporales.

### Dominio de Documentos
El sistema operará sobre una colección de aproximadamente **100 registros** (reportes de incidentes, bitácoras o artículos de noticias) estructurados en formato Markdown o JSON, que detallan descripciones de eventos delictivos para ser indexados mediante fragmentación (*chunking*) y almacenamiento vectorial de alta densidad (ChromaDB).

### Audiencia Objetivo
Investigadores de seguridad, analistas de inteligencia, periodistas de investigación o estudiantes de criminalística que requieran identificar conexiones ocultas entre múltiples reportes de crímenes de forma automatizada y rápida.



# Project Proposal - Phase 1

## Project Name: OSINT Assistant for Semantic Analysis and Criminal Case Correlation

### General Description
This AI-powered tool will process multiple text inputs containing narratives of relevant incidents and criminal events. The primary objective is to generate vector representations (*embeddings*) of the textual descriptions and perform semantic similarity searches. This will enable the analysis and correlation of criminal cases or news reports based on matches in operational narratives, *modus operandi*, or geographic and temporal patterns.

### Document Domain
The system will operate on a collection of approximately **100 records** (incident reports, logs, or news articles) structured in Markdown or JSON format. These records, detailing criminal events, will be indexed using text chunking and high-density vector storage (ChromaDB).

### Target Audience
Security investigators, intelligence analysts, investigative journalists, or forensic science students who need to quickly and automatically identify hidden connections across multiple crime reports.