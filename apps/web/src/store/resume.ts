// Resume intelligence, fully local: text is extracted in the browser and never uploaded or sent to any model.
import { createStore } from "./local";

export interface Resume { id: string; name: string; added: string; chars: number; skills: string[]; years: number | null; degrees: string[] }
export const resumes = createStore<{ list: Resume[]; active: string | null; rerank: boolean }>("atlas.resumes.v1", { list: [], active: null, rerank: false });

export const SKILL_VOCAB = ["python", "sql", "r", "excel", "power bi", "tableau", "looker", "qlik", "pandas", "numpy", "scikit-learn", "pyspark", "spark", "hadoop",
  "postgresql", "mysql", "sql server", "oracle", "snowflake", "bigquery", "redshift", "databricks", "duckdb", "dbt", "airflow", "kafka", "etl", "elt", "data modeling",
  "data warehousing", "aws", "azure", "gcp", "google cloud", "docker", "kubernetes", "git", "github", "statistics", "machine learning", "deep learning", "nlp",
  "tensorflow", "pytorch", "a/b testing", "forecasting", "regression", "time series", "sas", "stata", "spss", "vba", "javascript", "typescript", "java", "scala",
  "c++", "linux", "jira", "salesforce", "sap", "alteryx", "matplotlib", "seaborn", "plotly", "streamlit", "fastapi", "flask", "rest api", "data visualization",
  "dashboards", "reporting", "data quality", "data governance", "financial modeling", "risk analysis", "agile"];

export function extractSkills(text: string) {
  const t = ` ${text.toLowerCase().replace(/[^a-z0-9+#/.\- ]+/g, " ")} `;
  const skills = SKILL_VOCAB.filter(s => new RegExp(`(?<![a-z])${s.replace(/[.+/]/g, m => "\\" + m)}(?![a-z])`).test(t));
  const yrs = [...text.matchAll(/(\d{1,2})\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:professional\s+|work\s+|industry\s+)?experience/gi)].map(m => +m[1]);
  const degrees = [...new Set([...text.matchAll(/\b(M\.?S\.?|Master'?s|B\.?S\.?|B\.?E\.?|B\.?Tech|Bachelor'?s|Ph\.?D\.?|MBA)\b[^\n,;]{0,60}/g)].map(m => m[0].trim()))].slice(0, 4);
  return { skills, years: yrs.length ? Math.max(...yrs) : null, degrees };
}

export async function readFile(file: File): Promise<string> {
  const name = file.name.toLowerCase();
  if (name.endsWith(".pdf")) {
    const pdfjs = await import("pdfjs-dist");
    const worker = await import("pdfjs-dist/build/pdf.worker.min.mjs?url");
    pdfjs.GlobalWorkerOptions.workerSrc = worker.default;
    const doc = await pdfjs.getDocument({ data: new Uint8Array(await file.arrayBuffer()) }).promise;
    const pages: string[] = [];
    for (let i = 1; i <= doc.numPages; i++) {
      const c = await (await doc.getPage(i)).getTextContent();
      pages.push(c.items.map(it => ("str" in it ? it.str : "")).join(" "));
    }
    return pages.join("\n");
  }
  if (name.endsWith(".docx")) {
    const mammoth = await import("mammoth");
    return (await mammoth.extractRawText({ arrayBuffer: await file.arrayBuffer() })).value;
  }
  return file.text();
}

export const activeResume = (s = resumes.get()) => s.list.find(r => r.id === s.active) ?? null;
