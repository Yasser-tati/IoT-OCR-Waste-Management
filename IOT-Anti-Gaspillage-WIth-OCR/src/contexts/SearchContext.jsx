import { createContext, useContext, useState, useEffect } from 'react'
import { useLocation } from 'react-router-dom'

const SearchContext = createContext()

export function SearchProvider({ children }) {
  const [searchTerm, setSearchTerm] = useState('')
  const location = useLocation()

  // Clear search when navigating away from products page
  useEffect(() => {
    if (location.pathname !== '/products') {
      setSearchTerm('')
    }
  }, [location.pathname])

  return (
    <SearchContext.Provider value={{ searchTerm, setSearchTerm }}>
      {children}
    </SearchContext.Provider>
  )
}

export function useSearch() {
  const context = useContext(SearchContext)
  if (!context) {
    throw new Error('useSearch must be used within SearchProvider')
  }
  return context
}

