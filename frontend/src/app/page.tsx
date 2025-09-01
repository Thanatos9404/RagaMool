'use client'

import React, { useState, useRef } from 'react'
import { Upload, Mic, Link, Search, Music, Loader2, AlertTriangle, CheckCircle } from 'lucide-react'

interface IdentificationResult {
  title: string
  artist: string
  confidence: number
  source: string
}

interface SimilarityMatch {
  title: string
  artist: string
  release_year: number
  similarity_score: number
  genre?: string
  evidence_strength?: string
}

interface AnalysisResult {
  success: boolean
  summary: {
    verdict: string
    confidence: string
    risk_level: string
    total_matches: number
    high_similarity_count: number
    possible_inspiration_count: number
  }
  top_matches: SimilarityMatch[]
}

export default function RagaMool() {
  const [activeTab, setActiveTab] = useState<'upload' | 'url' | 'search' | 'record'>('upload')
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [identification, setIdentification] = useState<IdentificationResult | null>(null)
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null)
  const [error, setError] = useState<string | null>(null)

  const fileInputRef = useRef<HTMLInputElement>(null)
  const [isRecording, setIsRecording] = useState(false)
  const [urlInput, setUrlInput] = useState('')
  const [songSearch, setSongSearch] = useState({ title: '', artist: '' })

  const handleFileUpload = async (file: File) => {
    if (!file) return

    setIsAnalyzing(true)
    setError(null)

    try {
      // Step 1: Identify the song
      const formData = new FormData()
      formData.append('file', file)

      const identifyResponse = await fetch('/api/identify', {
        method: 'POST',
        body: formData
      })

      const identifyResult = await identifyResponse.json()

      if (!identifyResult.success) {
        throw new Error(identifyResult.error || 'Song identification failed')
      }

      setIdentification(identifyResult.identification)

      // Step 2: Perform similarity analysis
      const similarityResponse = await fetch('/api/similarity', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          type: 'file_path',
          file_path: file.name,
          features: identifyResult.features,
          metadata: identifyResult.identification
        })
      })

      const similarityResult = await similarityResponse.json()

      if (!similarityResult.success) {
        throw new Error(similarityResult.error || 'Similarity analysis failed')
      }

      setAnalysis(similarityResult)

    } catch (err) {
      setError(err instanceof Error ? err.message : 'Analysis failed')
    } finally {
      setIsAnalyzing(false)
    }
  }

  const handleUrlAnalysis = async () => {
    if (!urlInput.trim()) return

    setIsAnalyzing(true)
    setError(null)

    try {
      // Determine URL type
      let inputType = 'youtube_url'
      if (urlInput.includes('spotify.com')) {
        inputType = 'spotify_url'
      } else if (urlInput.includes('soundcloud.com')) {
        inputType = 'soundcloud_url'
      }

      // Step 1: Identify the song
      const identifyResponse = await fetch('/api/identify', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          type: inputType,
          url: urlInput
        })
      })

      const identifyResult = await identifyResponse.json()

      if (!identifyResult.success) {
        throw new Error(identifyResult.error || 'Song identification failed')
      }

      setIdentification(identifyResult.identification)

      // Step 2: Perform similarity analysis
      const similarityResponse = await fetch('/api/similarity', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          type: inputType,
          url: urlInput,
          metadata: identifyResult.identification
        })
      })

      const similarityResult = await similarityResponse.json()

      if (!similarityResult.success) {
        throw new Error(similarityResult.error || 'Similarity analysis failed')
      }

      setAnalysis(similarityResult)

    } catch (err) {
      setError(err instanceof Error ? err.message : 'Analysis failed')
    } finally {
      setIsAnalyzing(false)
    }
  }

  const handleSongSearch = async () => {
    if (!songSearch.title.trim()) return

    setIsAnalyzing(true)
    setError(null)

    try {
      const identifyResponse = await fetch('/api/identify', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          type: 'song_name',
          song_name: songSearch.title,
          artist_name: songSearch.artist
        })
      })

      const identifyResult = await identifyResponse.json()

      if (!identifyResult.success) {
        throw new Error(identifyResult.error || 'Song search failed')
      }

      setIdentification(identifyResult.identification)

      // Note: Song search has limited similarity analysis capability
      setAnalysis({
        success: true,
        summary: {
          verdict: 'Search-based analysis limited',
          confidence: 'Low',
          risk_level: 'Unknown',
          total_matches: 0,
          high_similarity_count: 0,
          possible_inspiration_count: 0
        },
        top_matches: []
      })

    } catch (err) {
      setError(err instanceof Error ? err.message : 'Search failed')
    } finally {
      setIsAnalyzing(false)
    }
  }

  const getRiskColor = (riskLevel: string) => {
    switch (riskLevel?.toLowerCase()) {
      case 'high': return 'text-red-400 bg-red-900/20'
      case 'medium': return 'text-yellow-400 bg-yellow-900/20'
      case 'low': return 'text-green-400 bg-green-900/20'
      default: return 'text-gray-400 bg-gray-900/20'
    }
  }

  const getConfidenceIcon = (confidence: string) => {
    switch (confidence?.toLowerCase()) {
      case 'high': return <CheckCircle className="w-5 h-5 text-green-400" />
      case 'medium': return <AlertTriangle className="w-5 h-5 text-yellow-400" />
      default: return <AlertTriangle className="w-5 h-5 text-gray-400" />
    }
  }

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Header */}
      <div className="text-center mb-12">
        <div className="flex items-center justify-center mb-4">
          <Music className="w-12 h-12 text-purple-400 mr-4" />
          <h1 className="text-5xl font-bold text-white">
            <span className="text-purple-400">Raga</span>Mool
          </h1>
        </div>
        <p className="text-xl text-purple-200">
          रागमूल - Root of Melody
        </p>
        <p className="text-gray-300 mt-2">
          Discover the original source of any tune with advanced audio analysis
        </p>
      </div>

      {/* Input Tabs */}
      <div className="bg-white/10 backdrop-blur-md rounded-2xl p-8 mb-8">
        <div className="flex flex-wrap gap-4 mb-8">
          {[
            { id: 'upload', label: 'Upload File', icon: Upload },
            { id: 'url', label: 'URL/Link', icon: Link },
            { id: 'search', label: 'Song Search', icon: Search },
            { id: 'record', label: 'Record/Hum', icon: Mic }
          ].map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => setActiveTab(id as any)}
              className={`flex items-center px-6 py-3 rounded-xl transition-all ${
                activeTab === id
                  ? 'bg-purple-500 text-white shadow-lg'
                  : 'bg-white/10 text-purple-200 hover:bg-white/20'
              }`}
            >
              <Icon className="w-5 h-5 mr-2" />
              {label}
            </button>
          ))}
        </div>

        {/* Input Content */}
        <div className="space-y-6">
          {activeTab === 'upload' && (
            <div
              className="border-2 border-dashed border-purple-400 rounded-xl p-12 text-center cursor-pointer hover:border-purple-300 transition-colors"
              onClick={() => fileInputRef.current?.click()}
            >
              <Upload className="w-16 h-16 text-purple-400 mx-auto mb-4" />
              <p className="text-white text-lg mb-2">Drop your audio file here or click to browse</p>
              <p className="text-purple-200">Supports MP3, WAV, M4A files</p>
              <input
                ref={fileInputRef}
                type="file"
                accept="audio/*"
                className="hidden"
                onChange={(e) => e.target.files?.[0] && handleFileUpload(e.target.files[0])}
              />
            </div>
          )}

          {activeTab === 'url' && (
            <div className="space-y-4">
              <input
                type="text"
                placeholder="Paste YouTube, Spotify, or SoundCloud URL..."
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                className="w-full px-4 py-3 bg-white/10 border border-purple-400 rounded-xl text-white placeholder-purple-200 focus:outline-none focus:border-purple-300"
              />
              <button
                onClick={handleUrlAnalysis}
                disabled={!urlInput.trim() || isAnalyzing}
                className="w-full bg-purple-500 hover:bg-purple-600 disabled:bg-gray-500 text-white px-6 py-3 rounded-xl transition-colors"
              >
                Analyze URL
              </button>
            </div>
          )}

          {activeTab === 'search' && (
            <div className="space-y-4">
              <input
                type="text"
                placeholder="Song title..."
                value={songSearch.title}
                onChange={(e) => setSongSearch({ ...songSearch, title: e.target.value })}
                className="w-full px-4 py-3 bg-white/10 border border-purple-400 rounded-xl text-white placeholder-purple-200 focus:outline-none focus:border-purple-300"
              />
              <input
                type="text"
                placeholder="Artist name (optional)..."
                value={songSearch.artist}
                onChange={(e) => setSongSearch({ ...songSearch, artist: e.target.value })}
                className="w-full px-4 py-3 bg-white/10 border border-purple-400 rounded-xl text-white placeholder-purple-200 focus:outline-none focus:border-purple-300"
              />
              <button
                onClick={handleSongSearch}
                disabled={!songSearch.title.trim() || isAnalyzing}
                className="w-full bg-purple-500 hover:bg-purple-600 disabled:bg-gray-500 text-white px-6 py-3 rounded-xl transition-colors"
              >
                Search Song
              </button>
            </div>
          )}

          {activeTab === 'record' && (
            <div className="text-center space-y-4">
              <div className="bg-orange-900/20 border border-orange-400 rounded-xl p-6">
                <Mic className="w-16 h-16 text-orange-400 mx-auto mb-4" />
                <p className="text-white text-lg mb-2">Recording Feature</p>
                <p className="text-orange-200">Recording functionality coming soon!</p>
                <p className="text-sm text-orange-300 mt-2">
                  Will support humming, singing, and live audio recording
                </p>
              </div>
            </div>
          )}
        </div>

        {/* Loading State */}
        {isAnalyzing && (
          <div className="text-center py-8">
            <Loader2 className="w-12 h-12 text-purple-400 animate-spin mx-auto mb-4" />
            <p className="text-white text-lg">Analyzing audio...</p>
            <p className="text-purple-200">This may take a few moments</p>
          </div>
        )}

        {/* Error Display */}
        {error && (
          <div className="bg-red-900/20 border border-red-400 rounded-xl p-6 text-center">
            <AlertTriangle className="w-8 h-8 text-red-400 mx-auto mb-2" />
            <p className="text-red-300">{error}</p>
          </div>
        )}
      </div>

      {/* Results Display */}
      {identification && (
        <div className="space-y-8">
          {/* Song Identification */}
          <div className="bg-white/10 backdrop-blur-md rounded-2xl p-8">
            <h2 className="text-2xl font-bold text-white mb-6 flex items-center">
              <Music className="w-6 h-6 mr-3 text-purple-400" />
              Song Identified
            </h2>

            <div className="bg-white/5 rounded-xl p-6">
              <h3 className="text-xl font-semibold text-white">{identification.title}</h3>
              <p className="text-purple-200 text-lg">{identification.artist}</p>
              <div className="flex items-center mt-4 space-x-4">
                <span className="text-sm text-gray-300">
                  Confidence: {Math.round(identification.confidence * 100)}%
                </span>
                <span className="text-sm text-gray-300">
                  Source: {identification.source}
                </span>
              </div>
            </div>
          </div>

          {/* Similarity Analysis */}
          {analysis && (
            <div className="bg-white/10 backdrop-blur-md rounded-2xl p-8">
              <h2 className="text-2xl font-bold text-white mb-6 flex items-center">
                <Search className="w-6 h-6 mr-3 text-purple-400" />
                Plagiarism Analysis
              </h2>

              {/* Verdict */}
              <div className="bg-white/5 rounded-xl p-6 mb-6">
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center">
                    {getConfidenceIcon(analysis.summary.confidence)}
                    <span className="ml-3 text-xl font-semibold text-white">
                      {analysis.summary.verdict}
                    </span>
                  </div>
                  <span className={`px-4 py-2 rounded-full text-sm font-medium ${getRiskColor(analysis.summary.risk_level)}`}>
                    {analysis.summary.risk_level} Risk
                  </span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-center">
                  <div className="bg-white/5 rounded-lg p-4">
                    <div className="text-2xl font-bold text-red-400">
                      {analysis.summary.high_similarity_count}
                    </div>
                    <div className="text-sm text-gray-300">High Similarity</div>
                  </div>
                  <div className="bg-white/5 rounded-lg p-4">
                    <div className="text-2xl font-bold text-yellow-400">
                      {analysis.summary.possible_inspiration_count}
                    </div>
                    <div className="text-sm text-gray-300">Possible Inspiration</div>
                  </div>
                  <div className="bg-white/5 rounded-lg p-4">
                    <div className="text-2xl font-bold text-purple-400">
                      {analysis.summary.total_matches}
                    </div>
                    <div className="text-sm text-gray-300">Total Matches</div>
                  </div>
                </div>
              </div>

              {/* Top Matches */}
              {analysis.top_matches.length > 0 && (
                <div>
                  <h3 className="text-lg font-semibold text-white mb-4">Top Similar Songs</h3>
                  <div className="space-y-4">
                    {analysis.top_matches.map((match, index) => (
                      <div key={index} className="bg-white/5 rounded-xl p-4">
                        <div className="flex justify-between items-start">
                          <div>
                            <h4 className="font-semibold text-white">{match.title}</h4>
                            <p className="text-purple-200">{match.artist}</p>
                            <p className="text-sm text-gray-300">
                              Released: {match.release_year} • {match.genre}
                            </p>
                          </div>
                          <div className="text-right">
                            <div className="text-lg font-bold text-white">
                              {Math.round(match.similarity_score * 100)}%
                            </div>
                            <div className="text-sm text-gray-300">
                              {match.evidence_strength || 'Similar'}
                            </div>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
