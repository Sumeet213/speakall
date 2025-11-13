"use client";

import { useState } from "react";

const LANGUAGES = [
  { code: "es", name: "Spanish", flag: "🇪🇸" },
  { code: "fr", name: "French", flag: "🇫🇷" },
  { code: "de", name: "German", flag: "🇩🇪" },
  { code: "ja", name: "Japanese", flag: "🇯🇵" },
  { code: "zh", name: "Chinese", flag: "🇨🇳" },
  { code: "ar", name: "Arabic", flag: "🇸🇦" },
  { code: "ru", name: "Russian", flag: "🇷🇺" },
  { code: "pt", name: "Portuguese", flag: "🇵🇹" },
];

const SAMPLE_APIS = [
  "https://jsonplaceholder.typicode.com/posts/1",
  "https://jsonplaceholder.typicode.com/users/1",
  "https://jsonplaceholder.typicode.com/comments?postId=1",
];

export default function Demo() {
  const [apiUrl, setApiUrl] = useState(SAMPLE_APIS[0]);
  const [language, setLanguage] = useState("es");
  const [loading, setLoading] = useState(false);
  const [englishData, setEnglishData] = useState(null);
  const [translatedData, setTranslatedData] = useState(null);
  const [timing, setTiming] = useState({ english: 0, translated: 0 });

  const fetchBoth = async () => {
    setLoading(true);
    setEnglishData(null);
    setTranslatedData(null);

    try {
      // Extract path from full URL
      // e.g., "https://jsonplaceholder.typicode.com/posts/1" → "/posts/1"
      const url = new URL(apiUrl);
      const path = url.pathname + url.search; // Include query params

      // Fetch English version DIRECTLY from original API (not through proxy)
      const enStart = performance.now();
      const enRes = await fetch(apiUrl);

      if (!enRes.ok) {
        throw new Error(`English request failed: ${enRes.status} ${enRes.statusText}`);
      }

      const enData = await enRes.json();
      const enTime = performance.now() - enStart;
      setEnglishData(enData);

      // Fetch translated version
      const trStart = performance.now();
      const trRes = await fetch(`http://localhost:8000${path}`, {
        headers: { "Accept-Language": language }
      });

      if (!trRes.ok) {
        throw new Error(`Translation request failed: ${trRes.status} ${trRes.statusText}`);
      }

      const trData = await trRes.json();
      const trTime = performance.now() - trStart;
      setTranslatedData(trData);

      setTiming({ english: Math.round(enTime), translated: Math.round(trTime) });
    } catch (error: any) {
      console.error("Error fetching:", error);
      const errorObj = {
        error: error.message,
        timestamp: new Date().toISOString(),
        apiUrl: apiUrl
      };
      setEnglishData(errorObj);
      setTranslatedData(errorObj);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 text-white p-8">
      {/* Header */}
      <div className="max-w-7xl mx-auto mb-8">
        <h1 className="text-5xl font-bold mb-2 bg-gradient-to-r from-blue-400 to-purple-500 bg-clip-text text-transparent">
          Babel Fish API Gateway
        </h1>
        <p className="text-gray-400 text-lg">
          Translate any REST API in real-time • Zero code changes required
        </p>
      </div>

      {/* Controls */}
      <div className="max-w-7xl mx-auto mb-8 space-y-4">
        {/* API URL */}
        <div>
          <label className="block text-sm font-medium mb-2">API Endpoint</label>
          <div className="flex gap-2">
            <input
              value={apiUrl}
              onChange={(e) => setApiUrl(e.target.value)}
              className="flex-1 bg-gray-800 p-3 rounded-lg border border-gray-700 focus:border-blue-500 focus:outline-none"
              placeholder="Enter any JSON API URL"
            />
          </div>
          <div className="flex gap-2 mt-2">
            {SAMPLE_APIS.map((url) => (
              <button
                key={url}
                onClick={() => setApiUrl(url)}
                className="text-xs bg-gray-700 hover:bg-gray-600 px-3 py-1 rounded"
              >
                {url.split("/").pop()}
              </button>
            ))}
          </div>
        </div>

        {/* Language Selection */}
        <div className="flex items-end gap-4">
          <div className="flex-1">
            <label className="block text-sm font-medium mb-2">Target Language</label>
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="w-full bg-gray-800 p-3 rounded-lg border border-gray-700 focus:border-blue-500 focus:outline-none"
            >
              {LANGUAGES.map((lang) => (
                <option key={lang.code} value={lang.code}>
                  {lang.flag} {lang.name}
                </option>
              ))}
            </select>
          </div>

          <button
            onClick={fetchBoth}
            disabled={loading}
            className="bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 px-8 py-3 rounded-lg font-semibold disabled:opacity-50 disabled:cursor-not-allowed transition-all"
          >
            {loading ? "Translating..." : "🚀 Translate"}
          </button>
        </div>
      </div>

      {/* Results */}
      {(englishData || translatedData) && (
        <div className="max-w-7xl mx-auto">
          {/* Stats */}
          <div className="grid grid-cols-2 gap-4 mb-4">
            <div className="bg-gray-800 p-4 rounded-lg border border-gray-700">
              <div className="text-sm text-gray-400">English Response</div>
              <div className="text-2xl font-bold">{timing.english}ms</div>
            </div>
            <div className="bg-gray-800 p-4 rounded-lg border border-gray-700">
              <div className="text-sm text-gray-400">Translated Response</div>
              <div className="text-2xl font-bold">{timing.translated}ms</div>
            </div>
          </div>

          {/* Split Screen */}
          <div className="grid grid-cols-2 gap-4">
            <Panel title="🇬🇧 English (Original)" data={englishData} />
            <Panel
              title={`${LANGUAGES.find((l) => l.code === language)?.flag} ${
                LANGUAGES.find((l) => l.code === language)?.name
              } (Translated)`}
              data={translatedData}
            />
          </div>
        </div>
      )}
    </div>
  );
}

function Panel({ title, data }: { title: string; data: any }) {
  return (
    <div className="bg-gray-800 rounded-lg border border-gray-700 overflow-hidden">
      <div className="bg-gray-900 px-6 py-4 border-b border-gray-700">
        <h2 className="text-lg font-semibold">{title}</h2>
      </div>
      <div className="p-6">
        <pre className="text-sm overflow-auto max-h-[600px] bg-gray-900 p-4 rounded border border-gray-700 font-mono">
          {JSON.stringify(data, null, 2)}
        </pre>
      </div>
    </div>
  );
}
