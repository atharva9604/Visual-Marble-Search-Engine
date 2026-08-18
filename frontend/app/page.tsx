// "use client";

// import { ChangeEvent, DragEvent, useRef, useState } from "react";

// type SearchResult = {
//   slab_id: string;
//   filename: string;
//   category: string;
//   similarity: number;
//   similarity_percentage: number;
//   image_url: string;
// };

// const ACCEPTED = ["image/jpeg", "image/png", "image/webp"];
// const MAX_SIZE = 20 * 1024 * 1024;
// const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// function formatSize(bytes: number) {
//   return bytes < 1024 * 1024 ? `${Math.ceil(bytes / 1024)} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`;
// }

// export default function Home() {
//   const inputRef = useRef<HTMLInputElement>(null);
//   const [file, setFile] = useState<File | null>(null);
//   const [preview, setPreview] = useState<string | null>(null);
//   const [results, setResults] = useState<SearchResult[]>([]);
//   const [error, setError] = useState<string | null>(null);
//   const [loading, setLoading] = useState(false);
//   const [dragging, setDragging] = useState(false);

//   const chooseFile = (selected?: File) => {
//     setError(null);
//     setResults([]);
//     if (!selected) return;
//     if (!ACCEPTED.includes(selected.type)) {
//       setFile(null); setPreview(null); setError("Use a JPG, JPEG, PNG, or WEBP image."); return;
//     }
//     if (selected.size > MAX_SIZE) {
//       setFile(null); setPreview(null); setError("Image is too large. The limit is 20 MB."); return;
//     }
//     if (preview) URL.revokeObjectURL(preview);
//     setFile(selected);
//     setPreview(URL.createObjectURL(selected));
//   };

//   const onDrop = (event: DragEvent<HTMLDivElement>) => {
//     event.preventDefault(); setDragging(false); chooseFile(event.dataTransfer.files[0]);
//   };
//   const onFileChange = (event: ChangeEvent<HTMLInputElement>) => chooseFile(event.target.files?.[0]);
//   const remove = () => { if (preview) URL.revokeObjectURL(preview); setFile(null); setPreview(null); setResults([]); setError(null); };

//   const search = async () => {
//     if (!file) return setError("Choose a marble image before searching.");
//     setLoading(true); setError(null); setResults([]);
//     try {
//       const form = new FormData(); form.append("image", file);
//       const response = await fetch(`${apiUrl}/api/search`, { method: "POST", body: form });
//       const body = await response.json().catch(() => ({}));
//       if (!response.ok) throw new Error(body.detail || "Search could not be completed.");
//       if (!body.results?.length) throw new Error("No results found. Index your inventory and try again.");
//       setResults(body.results);
//     } catch (cause) {
//       const message = cause instanceof Error ? cause.message : "Could not reach the search service.";
//       setError(message.includes("fetch") ? "Backend unavailable. Start FastAPI and try again." : message);
//     } finally { setLoading(false); }
//   };

//   return <main>
//     <section className="hero">
//       <div className="eyebrow"><span /> AI-powered inventory matching</div>
//       <h1>Marble Visual Search</h1>
//       <p>Upload a reference image to find the closest matches from your inventory.</p>
//     </section>

//     <section className="search-panel" aria-label="Visual search upload">
//       {!file ? <div
//         className={`dropzone ${dragging ? "dragging" : ""}`}
//         onDragEnter={(event) => { event.preventDefault(); setDragging(true); }}
//         onDragOver={(event) => event.preventDefault()}
//         onDragLeave={() => setDragging(false)}
//         onDrop={onDrop}
//       >
//         <div className="upload-icon">↑</div>
//         <h2>Drag &amp; drop your marble image here</h2>
//         <p>JPG, PNG, or WEBP · maximum 20 MB</p>
//         <button className="browse" onClick={() => inputRef.current?.click()}>Browse files</button>
//       </div> : <div className="selected-file">
//         {preview && <img src={preview} alt="Selected reference marble" />}
//         <div className="file-info"><span className="file-kicker">REFERENCE IMAGE</span><strong>{file.name}</strong><small>{formatSize(file.size)}</small></div>
//         <div className="file-actions"><button onClick={() => inputRef.current?.click()}>Replace</button><button className="remove" onClick={remove}>Remove</button></div>
//       </div>}
//       <input ref={inputRef} type="file" accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp" onChange={onFileChange} hidden />
//       {error && <p className="error" role="alert">{error}</p>}
//       <button className="search-button" onClick={search} disabled={!file || loading}>{loading ? <><i /> Analyzing marble...</> : "Find visual matches"}</button>
//     </section>

//     {results.length > 0 && <section className="results" aria-live="polite">
//       <div className="results-heading"><div><span className="eyebrow">SEARCH COMPLETE</span><h2>Top Matches</h2></div><p>Ranked by visual similarity, not probability.</p></div>
//       <div className="result-grid">
//         {results.map((result, index) => <article className="result-card" key={`${result.slab_id}-${result.filename}`}>
//           <div className="result-image"><img src={`${apiUrl}${result.image_url}`} alt={result.filename} /><span>#{index + 1}</span></div>
//           <div className="result-content"><p className="score">{result.similarity_percentage.toFixed(1)}% <small>match</small></p><p className="label">Visual Similarity</p><div className="metadata"><div><span>SLAB ID</span><strong>{result.slab_id}</strong></div><div><span>CATEGORY</span><strong>{result.category}</strong></div></div></div>
//         </article>)}
//       </div>
//     </section>}
//     {!results.length && !loading && <p className="empty-state">Your closest inventory matches will appear here.</p>}
//   </main>;
// }

"use client";

import { ChangeEvent, DragEvent, useRef, useState } from "react";

type SearchResult = {
  slab_id: string;
  filename: string;
  category: string;
  similarity: number;
  similarity_percentage: number;
  image_url: string;
};

const ACCEPTED = ["image/jpeg", "image/png", "image/webp"];
const MAX_SIZE = 20 * 1024 * 1024;
const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function formatSize(bytes: number) {
  return bytes < 1024 * 1024 ? `${Math.ceil(bytes / 1024)} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

export default function Home() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [results, setResults] = useState<SearchResult[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [showMoreMatches, setShowMoreMatches] = useState(false);

  const chooseFile = (selected?: File) => {
    setError(null);
    setResults([]);
    setShowMoreMatches(false);
    if (!selected) return;
    if (!ACCEPTED.includes(selected.type)) {
      setFile(null); setPreview(null); setError("Use a JPG, JPEG, PNG, or WEBP image."); return;
    }
    if (selected.size > MAX_SIZE) {
      setFile(null); setPreview(null); setError("Image is too large. The limit is 20 MB."); return;
    }
    if (preview) URL.revokeObjectURL(preview);
    setFile(selected);
    setPreview(URL.createObjectURL(selected));
  };

  const onDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault(); setDragging(false); chooseFile(event.dataTransfer.files[0]);
  };
  const onFileChange = (event: ChangeEvent<HTMLInputElement>) => chooseFile(event.target.files?.[0]);
  const remove = () => { if (preview) URL.revokeObjectURL(preview); setFile(null); setPreview(null); setResults([]); setShowMoreMatches(false); setError(null); };

  const search = async () => {
    if (!file) return setError("Choose a marble image before searching.");
    setLoading(true); setError(null); setResults([]); setShowMoreMatches(false);
    try {
      const form = new FormData(); form.append("image", file);
      const response = await fetch(`${apiUrl}/api/search`, { method: "POST", body: form });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body.detail || "Search could not be completed.");
      if (!body.results?.length) throw new Error("No results found. Index your inventory and try again.");
      setResults(body.results);
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : "Could not reach the search service.";
      setError(message.includes("fetch") ? "Backend unavailable. Start FastAPI and try again." : message);
    } finally { setLoading(false); }
  };

  return <main>
    <section className="hero">
      <div className="eyebrow"><span /> AI-powered inventory matching</div>
      <h1>Marble Visual Search</h1>
      <p>Upload a reference image to find the closest matches from your inventory.</p>
    </section>

    <section className="search-panel" aria-label="Visual search upload">
      {!file ? <div
        className={`dropzone ${dragging ? "dragging" : ""}`}
        onDragEnter={(event) => { event.preventDefault(); setDragging(true); }}
        onDragOver={(event) => event.preventDefault()}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
      >
        <div className="upload-icon">↑</div>
        <h2>Drag &amp; drop your marble image here</h2>
        <p>JPG, PNG, or WEBP · maximum 20 MB</p>
        <button className="browse" onClick={() => inputRef.current?.click()}>Browse files</button>
      </div> : <div className="selected-file">
        {preview && <img src={preview} alt="Selected reference marble" />}
        <div className="file-info"><span className="file-kicker">REFERENCE IMAGE</span><strong>{file.name}</strong><small>{formatSize(file.size)}</small></div>
        <div className="file-actions"><button onClick={() => inputRef.current?.click()}>Replace</button><button className="remove" onClick={remove}>Remove</button></div>
      </div>}
      <input ref={inputRef} type="file" accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp" onChange={onFileChange} hidden />
      {error && <p className="error" role="alert">{error}</p>}
      <button className="search-button" onClick={search} disabled={!file || loading}>{loading ? <><i /> Analyzing marble...</> : "Find visual matches"}</button>
    </section>

    {results.length > 0 && <section className="results" aria-live="polite">
      <div className="results-heading"><div><span className="eyebrow">SEARCH COMPLETE</span><h2>Best Match</h2></div><p>Ranked by visual similarity, not probability.</p></div>
      <article className="result-card best-match" key={`${results[0].slab_id}-${results[0].filename}`}>
        <div className="result-image"><img src={`${apiUrl}${results[0].image_url}`} alt={results[0].filename} /><span>#1</span></div>
        <div className="result-content"><p className="score">{results[0].similarity_percentage.toFixed(1)}% <small>match</small></p><p className="label">Visual Similarity</p><div className="metadata"><div><span>SLAB ID</span><strong>{results[0].slab_id}</strong></div><div><span>CATEGORY</span><strong>{results[0].category}</strong></div></div></div>
      </article>
      {results.length > 1 && <>
        <button className="more-matches-button" onClick={() => setShowMoreMatches((visible) => !visible)} aria-expanded={showMoreMatches}>
          {showMoreMatches ? "Hide additional matches" : `Show ${results.length - 1} more matches`}
        </button>
        {showMoreMatches && <div className="result-grid additional-matches">
          {results.slice(1).map((result, index) => <article className="result-card" key={`${result.slab_id}-${result.filename}`}>
            <div className="result-image"><img src={`${apiUrl}${result.image_url}`} alt={result.filename} /><span>#{index + 2}</span></div>
            <div className="result-content"><p className="score">{result.similarity_percentage.toFixed(1)}% <small>match</small></p><p className="label">Visual Similarity</p><div className="metadata"><div><span>SLAB ID</span><strong>{result.slab_id}</strong></div><div><span>CATEGORY</span><strong>{result.category}</strong></div></div></div>
          </article>)}
        </div>}
      </>}
    </section>}
    {!results.length && !loading && <p className="empty-state">Your closest inventory matches will appear here.</p>}
  </main>;
}
