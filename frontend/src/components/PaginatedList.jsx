import { useState } from 'react'
import '../styles/pagination.css'

const PAGE_SIZE = 10

export default function PaginatedList({ items, label, children }) {
  const [page, setPage] = useState(1)
  const totalPages = Math.max(1, Math.ceil(items.length / PAGE_SIZE))
  const currentPage = Math.min(page, totalPages)
  const start = (currentPage - 1) * PAGE_SIZE
  const end = Math.min(start + PAGE_SIZE, items.length)
  const firstButton = Math.max(1, Math.min(currentPage - 2, totalPages - 4))
  const pageNumbers = Array.from(
    { length: Math.min(5, totalPages) },
    (_, index) => firstButton + index,
  )

  return <>
    {children(items.slice(start, end))}
    <div className="list-pagination">
      <span className="muted small" role="status">
        Showing {items.length ? start + 1 : 0}–{end} of {items.length} records
      </span>
      {totalPages > 1 && <nav className="list-pagination-controls" aria-label={label + ' pagination'}>
        <button type="button" className="button button-outline button-small"
          disabled={currentPage === 1} onClick={() => setPage(currentPage - 1)}>Previous</button>
        {pageNumbers.map(number => <button key={number} type="button"
          className={'button button-small ' + (number === currentPage ? 'button-primary' : 'button-outline')}
          aria-label={'Page ' + number} aria-current={number === currentPage ? 'page' : undefined}
          onClick={() => setPage(number)}>{number}</button>)}
        <button type="button" className="button button-outline button-small"
          disabled={currentPage === totalPages} onClick={() => setPage(currentPage + 1)}>Next</button>
      </nav>}
    </div>
  </>
}
