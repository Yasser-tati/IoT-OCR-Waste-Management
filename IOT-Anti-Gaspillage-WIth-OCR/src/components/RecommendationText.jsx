import { Fragment } from 'react'

/**
 * Component to render formatted recommendation text with markdown-like formatting
 * Supports: **bold**, - bullet points, and line breaks
 */
function RecommendationText({ text, className = '' }) {
  if (!text) return null

  // Split by double line breaks to create paragraphs
  const paragraphs = text.split(/\n\n+/).filter(p => p.trim())

  const renderInlineBold = (content) => {
    const parts = content.split(/(\*\*.+?\*\*)/g)
    return parts.map((part, index) => {
      if (part.match(/^\*\*.+?\*\*$/)) {
        const boldText = part.replace(/\*\*/g, '')
        return <strong key={index} className="font-semibold text-surface-800">{boldText}</strong>
      }
      return <Fragment key={index}>{part}</Fragment>
    })
  }

  const renderParagraph = (paragraph, index) => {
    const lines = paragraph.split('\n').filter(l => l.trim())
    const elements = []
    let currentList = []
    let lastWasHeading = false
    
    lines.forEach((line, lineIndex) => {
      line = line.trim()
      
      // Check if it's a heading (starts with ** and ends with **)
      const headingMatch = line.match(/^\*\*(.+?)\*\*:?\s*$/)
      if (headingMatch) {
        // If we have a pending list, render it first
        if (currentList.length > 0) {
          elements.push(
            <ul key={`list-${lineIndex}`} className="list-disc space-y-1.5 mb-3 ml-5">
              {currentList}
            </ul>
          )
          currentList = []
        }
        elements.push(
          <h4 key={lineIndex} className={`font-semibold text-surface-900 mb-2.5 ${lastWasHeading ? 'mt-4' : index === 0 ? '' : 'mt-4'} text-base`}>
            {headingMatch[1]}
          </h4>
        )
        lastWasHeading = true
        return
      }
      lastWasHeading = false
      
      // Check if it's a bullet point (starts with - or •)
      if (line.match(/^[-•]\s+/)) {
        const content = line.replace(/^[-•]\s+/, '')
        currentList.push(
          <li key={lineIndex} className="leading-relaxed text-inherit">
            {renderInlineBold(content)}
          </li>
        )
        return
      }
      
      // If we have a pending list and this is not a bullet, render the list first
      if (currentList.length > 0) {
        elements.push(
          <ul key={`list-${lineIndex}`} className="list-disc space-y-1.5 mb-3 ml-5">
            {currentList}
          </ul>
        )
        currentList = []
      }
      
      // Regular paragraph text
      if (line.includes('**')) {
        elements.push(
          <p key={lineIndex} className="leading-relaxed mb-2.5 text-inherit">
            {renderInlineBold(line)}
          </p>
        )
      } else if (line) {
        elements.push(
          <p key={lineIndex} className="leading-relaxed mb-2.5 text-inherit">
            {line}
          </p>
        )
      }
    })
    
    // Render any remaining list items
    if (currentList.length > 0) {
      elements.push(
        <ul key={`list-end`} className="list-disc space-y-1.5 mb-3 ml-5">
          {currentList}
        </ul>
      )
    }
    
    return elements
  }

  return (
    <div className={className}>
      {paragraphs.map((paragraph, index) => (
        <Fragment key={index}>
          {renderParagraph(paragraph, index)}
        </Fragment>
      ))}
    </div>
  )
}

export default RecommendationText

