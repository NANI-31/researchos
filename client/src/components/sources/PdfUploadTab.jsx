import { FileUp, Upload } from 'lucide-react'
import { useRef, useState } from 'react'
import { Button } from '@/components/ui/Button'
import { Card, CardDescription, CardTitle } from '@/components/ui/Card'

export function PdfUploadTab({ onUpload, uploading }) {
  const inputRef = useRef(null)
  const [selectedFile, setSelectedFile] = useState(null)

  const handleFileChange = (e) => {
    const file = e.target.files?.[0]
    if (file) setSelectedFile(file)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!selectedFile) return
    const ok = await onUpload(selectedFile)
    if (ok) {
      setSelectedFile(null)
      if (inputRef.current) inputRef.current.value = ''
    }
  }

  return (
    <Card>
      <CardTitle>Upload PDF Document</CardTitle>
      <CardDescription>
        Upload research papers, technical specifications, or policy reports (PDF up to 15 MB).
      </CardDescription>

      <form onSubmit={handleSubmit} className="mt-4 space-y-4">
        <div
          onClick={() => inputRef.current?.click()}
          className="flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-line bg-canvas px-6 py-8 text-center transition hover:border-accent hover:bg-accent-soft/40"
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-accent-soft text-accent">
            <FileUp className="h-5 w-5" />
          </div>
          <p className="mt-3 text-sm font-semibold text-ink">
            {selectedFile ? selectedFile.name : 'Click to choose a PDF file'}
          </p>
          <p className="mt-1 text-xs text-ink-muted">
            {selectedFile
              ? `${(selectedFile.size / 1024).toFixed(1)} KB ready to ingest`
              : 'Page-numbered chunks + 384d embeddings indexed automatically'}
          </p>
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,application/pdf"
            onChange={handleFileChange}
            className="hidden"
          />
        </div>

        <div className="flex justify-end">
          <Button type="submit" size="sm" disabled={!selectedFile || uploading}>
            <Upload className="h-4 w-4" />
            <span>{uploading ? 'Uploading & Indexing...' : 'Upload & Index PDF'}</span>
          </Button>
        </div>
      </form>
    </Card>
  )
}
