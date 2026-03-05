import { useState, useRef, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Upload,
  Camera,
  X,
  Loader2,
  CheckCircle,
  AlertCircle,
  Video,
  VideoOff,
  Circle,
  Focus,
  ScanLine,
  Calendar,
  Clock,
  AlertTriangle,
  Sparkles,
  ChevronRight,
  RotateCcw,
  Package,
  ImageIcon,
  Shield,
  ChefHat,
} from 'lucide-react'
import { format } from 'date-fns'
import { fr } from 'date-fns/locale'
import api from '../services/api'
import RecommendationText from '../components/RecommendationText'
import { useNotifications } from '../contexts/NotificationContext'

function Scanner() {
  const [image, setImage] = useState(null)
  const [preview, setPreview] = useState(null)
  const [productName, setProductName] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [cameraMode, setCameraMode] = useState(false)
  const [stream, setStream] = useState(null)
  const [focusing, setFocusing] = useState(false)
  const fileInputRef = useRef(null)
  const videoRef = useRef(null)
  const canvasRef = useRef(null)
  const streamRef = useRef(null)
  const imageCaptureRef = useRef(null)
  const navigate = useNavigate()
  const { addNotification } = useNotifications()

  /* ─── Helper function to extract product name from filename ─── */
  const extractNameFromFilename = (fileName) => {
    if (!fileName) return ''
    
    // Skip generic camera capture names
    if (fileName.toLowerCase().includes('camera-capture')) {
      return ''
    }
    
    // Remove file extension
    const nameWithoutExt = fileName.replace(/\.[^/.]+$/, '')
    
    // Clean up the name: replace underscores/dashes with spaces, capitalize words
    const cleanedName = nameWithoutExt
      .replace(/[_-]/g, ' ') // Replace underscores and dashes with spaces
      .replace(/\s+/g, ' ') // Replace multiple spaces with single space
      .trim()
      .split(' ')
      .map(word => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
      .join(' ')
    
    return cleanedName
  }

  /* ─── Handlers (kept intact from original) ─── */
  const handleFileSelect = (e) => {
    const file = e.target.files[0]
    if (file) {
      setImage(file)
      setPreview(URL.createObjectURL(file))
      setResult(null)
      setError(null)
      
      // Extract product name from filename and set it if field is empty
      if (!productName) {
        const extractedName = extractNameFromFilename(file.name)
        if (extractedName) {
          setProductName(extractedName)
        }
      }
    }
  }

  const handleCameraClick = () => {
    fileInputRef.current?.click()
  }

  const startCamera = async () => {
    try {
      const constraints = {
        video: {
          facingMode: 'environment',
          width: { ideal: 1280 },
          height: { ideal: 720 },
        },
      }
      const mediaStream = await navigator.mediaDevices.getUserMedia(constraints)
      streamRef.current = mediaStream
      setStream(mediaStream)
      setCameraMode(true)

      const videoTrack = mediaStream.getVideoTracks()[0]
      if (window.ImageCapture && videoTrack) {
        try {
          imageCaptureRef.current = new ImageCapture(videoTrack)
        } catch (_) {}
      }

      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream
        videoRef.current.play().catch(() => {})
      }

      if (videoTrack) {
        setTimeout(async () => {
          try {
            const capabilities = videoTrack.getCapabilities?.() || {}
            if (capabilities.focusMode) {
              if (capabilities.focusMode.includes('continuous')) {
                await videoTrack.applyConstraints({ advanced: [{ focusMode: 'continuous' }] })
              } else if (capabilities.focusMode.includes('auto')) {
                await videoTrack.applyConstraints({ advanced: [{ focusMode: 'auto' }] })
              }
            }
          } catch (_) {}
        }, 500)
      }
    } catch (_) {
      setError("Cannot access camera. Check permissions.")
    }
  }

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop())
      streamRef.current = null
      setStream(null)
    }
    setCameraMode(false)
    if (videoRef.current) videoRef.current.srcObject = null
  }

  const triggerFocus = async (x = 0.5, y = 0.5) => {
    if (!streamRef.current) return
    const videoTrack = streamRef.current.getVideoTracks()[0]
    if (!videoTrack) return
    try {
      setFocusing(true)
      const capabilities = videoTrack.getCapabilities?.() || {}
      if (imageCaptureRef.current?.setOptions) {
        try {
          await imageCaptureRef.current.setOptions({ focusMode: 'single-shot', pointsOfInterest: [{ x, y }] })
          setTimeout(() => setFocusing(false), 1500)
          return
        } catch (_) {}
      }
      if (capabilities.focusMode) {
        if (capabilities.pointsOfInterest && capabilities.focusMode.includes('single-shot')) {
          try {
            await videoTrack.applyConstraints({ pointsOfInterest: [{ x, y }], advanced: [{ focusMode: 'single-shot' }] })
            setTimeout(() => setFocusing(false), 1500)
            return
          } catch (_) {}
        }
        if (capabilities.focusMode.includes('single-shot')) {
          try {
            await videoTrack.applyConstraints({ advanced: [{ focusMode: 'single-shot' }] })
            setTimeout(() => setFocusing(false), 1500)
            return
          } catch (_) {}
        }
        if (capabilities.focusDistance && capabilities.focusMode.includes('manual')) {
          try {
            await videoTrack.applyConstraints({ advanced: [{ focusMode: 'manual' }, { focusDistance: 0.2 }] })
            setTimeout(() => setFocusing(false), 1500)
            return
          } catch (_) {}
        }
        if (capabilities.focusMode.includes('auto') || capabilities.focusMode.includes('continuous')) {
          try {
            await videoTrack.applyConstraints({ advanced: [{ focusMode: 'auto' }] })
            await new Promise((r) => setTimeout(r, 100))
            await videoTrack.applyConstraints({ advanced: [{ focusMode: 'continuous' }] })
          } catch (_) {}
        }
      }
      setTimeout(() => setFocusing(false), 1500)
    } catch (_) {
      setFocusing(false)
    }
  }

  const handleVideoTap = async (e) => {
    if (!streamRef.current || !videoRef.current) return
    const rect = videoRef.current.getBoundingClientRect()
    const x = (e.clientX - rect.left) / rect.width
    const y = (e.clientY - rect.top) / rect.height
    await triggerFocus(x, y)
  }

  const captureFromCamera = () => {
    if (!videoRef.current || !canvasRef.current) return
    const video = videoRef.current
    const canvas = canvasRef.current
    const context = canvas.getContext('2d')
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    context.drawImage(video, 0, 0, canvas.width, canvas.height)
    canvas.toBlob(async (blob) => {
      if (blob) {
        const file = new File([blob], 'camera-capture.jpg', { type: 'image/jpeg' })
        setImage(file)
        setPreview(URL.createObjectURL(blob))
        setResult(null)
        setError(null)
        await handleScanWithFile(file)
      }
    }, 'image/jpeg', 0.95)
  }

  // Helper function to extract product name from OCR text
  const extractProductName = (extractedText) => {
    if (!extractedText) {
      console.log('[Product Name Extraction] No extracted text provided')
      return ''
    }
    
    console.log('[Product Name Extraction] Raw OCR text:', extractedText)
    
    // Split by newlines, spaces, and common separators
    const lines = extractedText
      .split(/\n|,|;|\|/)
      .map(line => line.trim())
      .filter(line => line.length > 0)
    
    console.log('[Product Name Extraction] Split into lines:', lines)
    
    if (lines.length === 0) return ''
    
    // Common words/phrases to skip (dates, expiry labels, etc.)
    const skipPatterns = [
      /^\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4}$/, // Date patterns like 17/02/2026
      /^exp:?\s*\d/i, // EXP: 17/02/2026
      /exp|expiry|expiration|best before|use by|dlc|date limite/i,
      /^\d+$/, // Pure numbers
      /^[A-Z]{1,3}$/, // Single letters or short acronyms
      /^ingredients?$/i,
      /^net weight|poids net/i,
      /^manufactured|fabriqué/i,
      /^new!?$/i, // Just "NEW" or "NEW!"
      /^cheesy flavor|cheese flavor$/i, // Flavor descriptions
    ]
    
    // Find the first meaningful line (not a date, not too short, not a skip pattern)
    for (const line of lines) {
      // Clean the line - remove common prefixes like "NEW!" that might be attached
      let cleanLine = line.replace(/^new!?\s+/i, '').trim()
      
      // Skip if it matches any skip pattern
      if (skipPatterns.some(pattern => pattern.test(cleanLine))) {
        console.log(`[Product Name Extraction] Skipping line (matches skip pattern): "${cleanLine}"`)
        continue
      }
      
      // Skip if too short (less than 3 characters)
      if (cleanLine.length < 3) {
        console.log(`[Product Name Extraction] Skipping line (too short): "${cleanLine}"`)
        continue
      }
      
      // Skip if it's mostly numbers or special characters
      const letterCount = (cleanLine.match(/[a-zA-Z]/g) || []).length
      if (letterCount < cleanLine.length * 0.4) {
        console.log(`[Product Name Extraction] Skipping line (not enough letters): "${cleanLine}"`)
        continue
      }
      
      // Skip if it contains date patterns anywhere in the line
      if (/\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4}/.test(cleanLine)) {
        console.log(`[Product Name Extraction] Skipping line (contains date): "${cleanLine}"`)
        continue
      }
      
      // Extract just the product name part if there are multiple words
      // Look for capitalized words that might be the brand name
      const words = cleanLine.split(/\s+/)
      const capitalizedWords = words.filter(word => {
        const firstChar = word.charAt(0)
        return /[A-Z]/.test(firstChar) && word.length > 2
      })
      
      // If we found capitalized words, use them (likely the brand name)
      if (capitalizedWords.length > 0) {
        const productName = capitalizedWords.join(' ')
        console.log(`[Product Name Extraction] ✅ Selected product name from capitalized words: "${productName}"`)
        return productName
      }
      
      // This looks like a product name
      console.log(`[Product Name Extraction] ✅ Selected product name: "${cleanLine}"`)
      return cleanLine
    }
    
    // Fallback: try to find capitalized words in the entire text
    const allWords = extractedText.split(/\s+/)
    const capitalizedWords = allWords.filter(word => {
      const cleaned = word.replace(/[^a-zA-Z]/g, '')
      return cleaned.length > 2 && /^[A-Z]/.test(cleaned)
    })
    
    if (capitalizedWords.length > 0) {
      const fallback = capitalizedWords.slice(0, 3).join(' ') // Take first 3 capitalized words
      console.log(`[Product Name Extraction] Using fallback from capitalized words: "${fallback}"`)
      return fallback
    }
    
    // Final fallback: return first line if nothing else matches (but clean it first)
    const fallback = lines[0]?.replace(/^new!?\s+/i, '').trim() || ''
    console.log(`[Product Name Extraction] Using final fallback: "${fallback}"`)
    return fallback
  }

  const handleScanWithFile = async (fileToScan) => {
    if (!fileToScan) return
    try {
      setLoading(true)
      setError(null)
      setResult(null)
      const response = await api.scanProduct(fileToScan, productName)
      if (response.success) {
        setResult(response)
        
        // Extract product name from OCR if field is empty
        let finalProductName = productName
        if (!productName && response.extracted_text) {
          console.log('[Scanner] Extracting product name from OCR text...')
          const extractedName = extractProductName(response.extracted_text)
          console.log('[Scanner] Extracted name:', extractedName)
          if (extractedName) {
            finalProductName = extractedName
            setProductName(extractedName) // Update the input field
            console.log('[Scanner] Product name set to:', extractedName)
          } else {
            console.log('[Scanner] No product name extracted from OCR text')
          }
        }
        
        // Fallback if no name found
        if (!finalProductName) {
          finalProductName = extractProductName(response.extracted_text) || 'Product'
          console.log('[Scanner] Using fallback product name:', finalProductName)
        }
        
        try {
          await api.createProduct({
            name: finalProductName,
            expiration_date: response.expiration_date,
            image_url: response.image_url,
            recommendation: response.recommendation,
          })
          addNotification({
            type: 'success',
            isToast: true,
            title: 'Product Added',
            message: `${finalProductName} has been added to your products list`,
          })
        } catch (err) {
          addNotification({
            type: 'warning',
            isToast: true,
            title: 'Warning',
            message: 'Product scanned but failed to save. Please try again.',
          })
        }
      } else {
        setError(response.message || response.error || 'Scan failed')
        setResult(response)
        addNotification({
          type: 'error',
          isToast: true,
          title: 'Scan Failed',
          message: response.message || response.error || 'Could not extract expiration date from image',
        })
      }
    } catch (err) {
      setError(err.message || 'Error scanning image')
      addNotification({
        type: 'error',
        isToast: true,
        title: 'Error',
        message: err.message || 'Error scanning image',
      })
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (videoRef.current && stream && cameraMode) {
      videoRef.current.srcObject = stream
      videoRef.current.play().catch(() => {})
    }
  }, [stream, cameraMode])

  useEffect(() => {
    if (!cameraMode || !streamRef.current) return
    const videoTrack = streamRef.current.getVideoTracks()[0]
    if (!videoTrack) return
    const interval = setInterval(async () => {
      try {
        const caps = videoTrack.getCapabilities?.() || {}
        if (caps.focusMode) {
          const mode = caps.focusMode.includes('continuous') ? 'continuous' : 'auto'
          if (caps.focusMode.includes(mode)) await videoTrack.applyConstraints({ advanced: [{ focusMode: mode }] })
        }
      } catch (_) {}
    }, 2000)
    return () => clearInterval(interval)
  }, [cameraMode])

  useEffect(() => {
    return () => {
      if (streamRef.current) streamRef.current.getTracks().forEach((t) => t.stop())
      if (videoRef.current) videoRef.current.srcObject = null
    }
  }, [])

  const handleRemoveImage = () => {
    setImage(null)
    setPreview(null)
    setResult(null)
    setError(null)
    setProductName('')
    if (fileInputRef.current) fileInputRef.current.value = ''
    if (cameraMode) stopCamera()
  }

  const handleScan = async () => {
    if (!image) { setError('Please select an image'); return }
    await handleScanWithFile(image)
  }

  const handleNewScan = () => {
    setImage(null)
    setPreview(null)
    setResult(null)
    setError(null)
    setProductName('')
    if (fileInputRef.current) fileInputRef.current.value = ''
    if (cameraMode) stopCamera()
  }

  /* ─── Status helpers ─── */
  const getStatusConfig = (status) => {
    switch (status) {
      case 'expired':
        return {
          label: 'Expired',
          badge: 'badge-danger',
          icon: AlertTriangle,
          iconColor: 'text-danger-600',
          bg: 'bg-danger-50',
          border: 'border-danger-200',
          text: 'text-danger-700',
        }
      case 'alert':
        return {
          label: 'Near Expiry',
          badge: 'badge-warning',
          icon: Clock,
          iconColor: 'text-warning-600',
          bg: 'bg-warning-50',
          border: 'border-warning-200',
          text: 'text-warning-700',
        }
      default:
        return {
          label: 'Valid',
          badge: 'badge-success',
          icon: CheckCircle,
          iconColor: 'text-success-600',
          bg: 'bg-success-50',
          border: 'border-success-200',
          text: 'text-success-700',
        }
    }
  }

  /* ─── Render ─── */
  return (
    <div className="space-y-8 animate-fade-in">
      {/* ─── Page Header ─── */}
      <div>
        <h1 className="text-2xl lg:text-3xl font-bold text-surface-900 tracking-tight">
          Smart Scanner
        </h1>
        <p className="mt-1 text-surface-500 text-sm">
          Capture or upload product packaging to extract expiry dates via AI-powered OCR
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-8">
        {/* ═══════════ LEFT — Scanner Input ═══════════ */}
        <div className="lg:col-span-3 space-y-6">
          <div className="card overflow-hidden">
            {/* Card header */}
            <div className="flex items-center justify-between px-6 py-4 border-b border-surface-100">
              <div className="flex items-center gap-2">
                <ScanLine className="w-5 h-5 text-brand-600" />
                <h2 className="section-title">
                  {cameraMode ? 'Live Camera Feed' : 'Image Input'}
                </h2>
              </div>
              <div className="flex gap-2">
                {!cameraMode ? (
                  <button onClick={startCamera} className="btn btn-sm btn-primary">
                    <Video className="w-4 h-4" />
                    Camera
                  </button>
                ) : (
                  <button onClick={stopCamera} className="btn btn-sm btn-secondary">
                    <VideoOff className="w-4 h-4" />
                    Stop
                  </button>
                )}
              </div>
            </div>

            {/* Scanner body */}
            <div className="p-6">
              {cameraMode ? (
                /* ── Camera mode ── */
                <div className="space-y-4">
                  <div
                    className="relative bg-surface-900 rounded-xl overflow-hidden"
                    style={{ minHeight: '380px', aspectRatio: '16/9' }}
                  >
                    <video
                      ref={videoRef}
                      autoPlay
                      playsInline
                      muted
                      className="w-full h-full object-contain cursor-pointer"
                      style={{ display: 'block', minHeight: '380px' }}
                      onClick={handleVideoTap}
                      onTouchStart={handleVideoTap}
                      onLoadedMetadata={() => videoRef.current?.play().catch(() => {})}
                    />
                    {/* Scan overlay */}
                    <div className="absolute inset-0 pointer-events-none">
                      {/* Corner brackets */}
                      <div className="absolute top-6 left-6 w-12 h-12 border-t-2 border-l-2 border-white/60 rounded-tl-lg" />
                      <div className="absolute top-6 right-6 w-12 h-12 border-t-2 border-r-2 border-white/60 rounded-tr-lg" />
                      <div className="absolute bottom-6 left-6 w-12 h-12 border-b-2 border-l-2 border-white/60 rounded-bl-lg" />
                      <div className="absolute bottom-6 right-6 w-12 h-12 border-b-2 border-r-2 border-white/60 rounded-br-lg" />
                      {/* Center crosshair */}
                      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2">
                        <div className="w-16 h-16 border border-white/30 rounded-full" />
                        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-1 h-1 bg-white rounded-full" />
                      </div>
                    </div>
                    {focusing && (
                      <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                        <div className="w-20 h-20 border-2 border-brand-400 rounded-full animate-ping opacity-60" />
                        <div className="absolute w-20 h-20 border-2 border-brand-400 rounded-full" />
                      </div>
                    )}
                    {loading && (
                      <div className="absolute inset-0 bg-surface-900/70 backdrop-blur-sm flex flex-col items-center justify-center z-10 gap-3">
                        <Loader2 className="w-10 h-10 text-brand-400 animate-spin" />
                        <span className="text-sm font-medium text-white/80">Analyzing...</span>
                      </div>
                    )}
                  </div>
                  <canvas ref={canvasRef} className="hidden" />
                  <div className="flex gap-3">
                    <button
                      onClick={() => triggerFocus(0.5, 0.5)}
                      disabled={loading || focusing}
                      className="btn btn-md btn-secondary"
                      title="Adjust focus"
                    >
                      <Focus className="w-5 h-5" />
                    </button>
                    <button
                      onClick={captureFromCamera}
                      disabled={loading}
                      className="flex-1 btn btn-lg btn-primary"
                    >
                      <Circle className="w-5 h-5" />
                      Capture & Analyze
                    </button>
                  </div>
                  <p className="text-xs text-surface-400 text-center">
                    Tap the video or the focus button to adjust focus for close-up scanning
                  </p>
                </div>
              ) : !preview ? (
                /* ── Upload drop zone ── */
                <div
                  onClick={handleCameraClick}
                  className="group border-2 border-dashed border-surface-200 rounded-xl p-12 text-center cursor-pointer hover:border-brand-400 hover:bg-brand-50/30 transition-all duration-300"
                >
                  <div className="w-16 h-16 rounded-2xl bg-surface-100 group-hover:bg-brand-100 flex items-center justify-center mx-auto mb-4 transition-colors">
                    <ImageIcon className="w-7 h-7 text-surface-400 group-hover:text-brand-600 transition-colors" />
                  </div>
                  <p className="text-surface-700 font-medium mb-1">
                    Click to upload an image
                  </p>
                  <p className="text-sm text-surface-400">
                    PNG, JPG, JPEG, WEBP supported
                  </p>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    onChange={handleFileSelect}
                    className="hidden"
                  />
                </div>
              ) : (
                /* ── Image preview ── */
                <div className="relative group flex items-center justify-center bg-surface-50 rounded-xl overflow-hidden" style={{ maxHeight: '380px' }}>
                  <img
                    src={preview}
                    alt="Preview"
                    className="max-w-full max-h-[380px] object-contain rounded-xl"
                  />
                  <button
                    onClick={handleRemoveImage}
                    className="absolute top-3 right-3 w-8 h-8 bg-surface-900/60 backdrop-blur-sm text-white rounded-lg flex items-center justify-center hover:bg-danger-600 transition-colors"
                    aria-label="Remove image"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>
              )}

              {/* Product name input */}
              <div className="mt-5">
                <label className="block text-sm font-medium text-surface-700 mb-2">
                  Product name <span className="text-surface-400 font-normal">(optional)</span>
                </label>
                <input
                  type="text"
                  value={productName}
                  onChange={(e) => setProductName(e.target.value)}
                  placeholder="e.g. Milk, Yogurt, Cheese..."
                  className="input"
                />
              </div>

              {/* Analyze button (non-camera mode) */}
              {!cameraMode && (
                <div className="mt-5">
                  <button
                    onClick={handleScan}
                    disabled={!image || loading}
                    className="w-full btn btn-lg btn-primary"
                  >
                    {loading ? (
                      <>
                        <Loader2 className="w-5 h-5 animate-spin" />
                        Analyzing...
                      </>
                    ) : (
                      <>
                        <Upload className="w-5 h-5" />
                        Analyze Image
                      </>
                    )}
                  </button>
                </div>
              )}

              {/* Action buttons - shown after scan */}
              {result && result.success && (
                <div className="mt-5 flex gap-3">
                  <button onClick={handleNewScan} className="flex-1 btn btn-md btn-secondary">
                    <RotateCcw className="w-4 h-4" />
                    New Scan
                  </button>
                  <button onClick={() => navigate('/products')} className="flex-1 btn btn-md btn-primary">
                    <Package className="w-4 h-4" />
                    View Products
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* ═══════════ RIGHT — Results ═══════════ */}
        <div className="lg:col-span-2 space-y-6">
          {/* Error */}
          {error && (
            <div className="card border-danger-200 bg-danger-50 p-5 animate-slide-up">
              <div className="flex items-start gap-3">
                <div className="w-9 h-9 rounded-lg bg-danger-100 flex items-center justify-center flex-shrink-0">
                  <AlertCircle className="w-5 h-5 text-danger-600" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-danger-800">Error</h3>
                  <p className="text-sm text-danger-700 mt-0.5">{error}</p>
                </div>
              </div>
            </div>
          )}

          {/* Successful Result */}
          {result && result.success && (() => {
            const cfg = getStatusConfig(result.status)
            const StatusIcon = cfg.icon
            return (
              <div className="space-y-5 animate-slide-up">
                {/* Product Info Card */}
                <div className="card overflow-hidden">
                  <div className="px-6 py-4 border-b border-surface-100 flex items-center gap-2">
                    <CheckCircle className="w-5 h-5 text-success-600" />
                    <h2 className="section-title">Scan Result</h2>
                    <span className={`badge ${cfg.badge} ml-auto`}>
                      <StatusIcon className="w-3.5 h-3.5" />
                      {cfg.label}
                    </span>
                  </div>
                  <div className="p-6 space-y-5">
                    {/* Expiry date */}
                    <div className="flex items-center gap-4">
                      <div className="w-11 h-11 rounded-xl bg-surface-100 flex items-center justify-center flex-shrink-0">
                        <Calendar className="w-5 h-5 text-surface-500" />
                      </div>
                      <div>
                        <p className="text-xs font-medium text-surface-500 uppercase tracking-wider">
                          Expiry Date
                        </p>
                        <p className="text-lg font-bold text-surface-900 tracking-tight">
                          {format(new Date(result.expiration_date), 'd MMMM yyyy', { locale: fr })}
                        </p>
                      </div>
                    </div>

                    {/* Days remaining */}
                    <div className="flex items-center gap-4">
                      <div className={`w-11 h-11 rounded-xl flex items-center justify-center flex-shrink-0 ${cfg.bg}`}>
                        <StatusIcon className={`w-5 h-5 ${cfg.iconColor}`} />
                      </div>
                      <div>
                        <p className="text-xs font-medium text-surface-500 uppercase tracking-wider">
                          Days Remaining
                        </p>
                        <p className={`text-lg font-bold tracking-tight ${cfg.text}`}>
                          {result.days_remaining} day{result.days_remaining !== 1 ? 's' : ''}
                        </p>
                      </div>
                    </div>

                    {/* Confidence */}
                    {result.filter_infos?.[0]?.filter_info?.confidence != null && (
                      <div className="flex items-center gap-4">
                        <div className="w-11 h-11 rounded-xl bg-brand-50 flex items-center justify-center flex-shrink-0">
                          <Sparkles className="w-5 h-5 text-brand-600" />
                        </div>
                        <div className="flex-1">
                          <p className="text-xs font-medium text-surface-500 uppercase tracking-wider">
                            Confidence Score
                          </p>
                          <div className="flex items-center gap-3 mt-1">
                            <div className="flex-1 h-2 bg-surface-100 rounded-full overflow-hidden">
                              <div
                                className="h-full bg-brand-500 rounded-full transition-all duration-1000"
                                style={{
                                  width: `${(result.filter_infos[0].filter_info.confidence * 100).toFixed(0)}%`,
                                }}
                              />
                            </div>
                            <span className="text-sm font-bold text-surface-900">
                              {(result.filter_infos[0].filter_info.confidence * 100).toFixed(1)}%
                            </span>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                </div>

                {/* AI Recommendation */}
                {result.recommendation && (
                  <div className={`card overflow-hidden ${cfg.bg} border ${cfg.border}`}>
                    <div className={`px-6 py-4 border-b ${cfg.border} flex items-center gap-2`}>
                      {result.status === 'expired' ? (
                        <Shield className="w-5 h-5 text-danger-600" />
                      ) : (
                        <ChefHat className="w-5 h-5 text-warning-600" />
                      )}
                      <h3 className="text-sm font-semibold text-surface-900">
                        {result.status === 'expired' ? 'Safety Alert' : 'AI Recommendation'}
                      </h3>
                    </div>
                    <div className="p-6">
                      <RecommendationText 
                        text={result.recommendation} 
                        className={`text-sm ${cfg.text || 'text-surface-700'}`}
                      />
                    </div>
                  </div>
                )}

                {/* Extracted text (collapsible) */}
                {result.extracted_text && (
                  <details className="card overflow-hidden group">
                    <summary className="px-6 py-4 flex items-center justify-between cursor-pointer hover:bg-surface-50 transition-colors">
                      <div className="flex items-center gap-2">
                        <ScanLine className="w-4 h-4 text-surface-400" />
                        <span className="text-sm font-medium text-surface-700">Raw OCR Output</span>
                      </div>
                      <ChevronRight className="w-4 h-4 text-surface-400 group-open:rotate-90 transition-transform" />
                    </summary>
                    <div className="px-6 pb-5 pt-0">
                      <pre className="text-xs text-surface-600 font-mono bg-surface-50 rounded-lg p-4 whitespace-pre-wrap overflow-x-auto">
                        {result.extracted_text}
                      </pre>
                    </div>
                  </details>
                )}

                {/* Detected regions (collapsible) */}
                {(result.cropped_image_url || result.all_cropped_image_urls?.length > 0) && (
                  <details className="card overflow-hidden group">
                    <summary className="px-6 py-4 flex items-center justify-between cursor-pointer hover:bg-surface-50 transition-colors">
                      <div className="flex items-center gap-2">
                        <ImageIcon className="w-4 h-4 text-surface-400" />
                        <span className="text-sm font-medium text-surface-700">Detected Regions</span>
                      </div>
                      <ChevronRight className="w-4 h-4 text-surface-400 group-open:rotate-90 transition-transform" />
                    </summary>
                    <div className="px-6 pb-5 pt-0 space-y-3">
                      {result.cropped_image_url && (
                        <div>
                          <p className="text-xs text-surface-500 mb-2 font-medium">Primary region (used for OCR):</p>
                          <img
                            src={result.cropped_image_url}
                            alt="Primary cropped region"
                            className="w-full h-auto rounded-lg ring-2 ring-brand-200"
                          />
                        </div>
                      )}
                      {result.all_cropped_image_urls?.length > 0 && (
                        <div>
                          <p className="text-xs text-surface-500 mb-2">
                            Other regions ({result.all_cropped_image_urls.length}):
                          </p>
                          <div className="grid grid-cols-2 gap-2">
                            {result.all_cropped_image_urls.map((url, idx) => (
                              <img
                                key={idx}
                                src={url}
                                alt={`Region ${idx + 1}`}
                                className="w-full h-auto rounded-lg border border-surface-200"
                              />
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  </details>
                )}
              </div>
            )
          })()}

          {/* Partial result (date not found) */}
          {result && !result.success && result.extracted_text && (
            <div className="space-y-5 animate-slide-up">
              <div className="card overflow-hidden">
                <div className="px-6 py-4 border-b border-surface-100 flex items-center gap-2">
                  <AlertCircle className="w-5 h-5 text-warning-600" />
                  <h2 className="section-title">Date Not Found</h2>
                </div>
                <div className="p-6 space-y-4">
                  <p className="text-sm text-surface-600">
                    Text was extracted but no valid expiry date was detected. Please ensure the date is in DD/MM/YYYY or DD-MM-YYYY format.
                  </p>

                  {result.extracted_text && (
                    <div>
                      <p className="text-xs font-medium text-surface-500 mb-2 uppercase tracking-wider">
                        Extracted Text
                      </p>
                      <pre className="text-xs text-surface-600 font-mono bg-surface-50 rounded-lg p-4 whitespace-pre-wrap">
                        {result.extracted_text}
                      </pre>
                    </div>
                  )}

                  <button onClick={handleNewScan} className="w-full btn btn-md btn-primary">
                    <RotateCcw className="w-4 h-4" />
                    Try Again
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Empty state */}
          {!result && !error && !loading && (
            <div className="card p-8 text-center">
              <div className="w-16 h-16 rounded-2xl bg-surface-100 flex items-center justify-center mx-auto mb-4">
                <ScanLine className="w-7 h-7 text-surface-400" />
              </div>
              <h3 className="text-sm font-semibold text-surface-700 mb-1">
                No scan results yet
              </h3>
              <p className="text-xs text-surface-400 max-w-[240px] mx-auto">
                Upload an image or use the camera to scan a product's expiry date
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default Scanner
