import { useState } from 'react'
import './App.css'
import Navbar from './components/Navbar.jsx'
import PlayerSearch from './components/PlayerSearch.jsx'
import PlayerTable from './components/PlayerTable.jsx'

function App() {
  return (
  <>
    <Navbar/>
    <PlayerSearch/>
  </>
 )
}

export default App
