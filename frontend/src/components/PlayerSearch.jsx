import { useState, useEffect } from 'react'
import PlayerTable from './PlayerTable.jsx'
function PlayerSearch(){
    const link = "http://127.0.0.1:8000";
    const [playerName, setPlayerName] = useState("");
    const [playerOptions, setPlayerOptions] = useState([]);
    const [selectedPlayer, setSelectedPlayer] = useState(2544);

    useEffect(()=>{
        async function fetchData(){
            const response = await fetch(link+"/searchPlayer/"+encodeURIComponent(playerName));
            const data = await response.json();
            setPlayerOptions(data);
        }
        if (playerName.trim() !== "") fetchData();
    },[playerName])
    
    function updateSearch(e){
        setPlayerName(e.target.value)
    } 

    return(
    <>
        <h2>Player Spotlight / 2026-27</h2>
        <input value={playerName} type="text" placeholder="Search by name" onChange={updateSearch}></input>
        <div id="options">
            {playerOptions.map((player) => (
                <button value = {player[0]} key = {player[0]} onClick = {()=> setSelectedPlayer(player[0])}>
                    {player[1] + " " + player[2]}
                </button>
            ))}
        </div>
        {selectedPlayer!=null && <PlayerTable selectedPlayer={selectedPlayer}/>}
    </>)
}
export default PlayerSearch 