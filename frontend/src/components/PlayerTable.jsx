import { useState, useEffect } from 'react'
function PlayerTable({selectedPlayer}){
    const link = "http://127.0.0.1:8000";
    const statCats = ["MIN", "PTS", "REB", "AST", "STL", "BLK", "TO", "PF", "OREB", "DREB", "FG", "FGA", "3P", "3PA", "FT", "FTA", "+/-"];
    const [data, setData] = useState();
    useEffect(()=>{
        async function fetchTableStats(){
            const response = await fetch(link+"/playerStats/"+selectedPlayer);
            setData(await response.json());
        }
        fetchTableStats();
    } ,[selectedPlayer])
    return(
    <>
        <table>
            <thead><tr>{statCats.map((c)=>(<th key = {c}>{c}</th>))}</tr></thead>
            <tbody>
                {data!=null && data.map((game)=>(<tr>
                {/* Add key later */}
                {Object.values(game).map((value)=>(<td value={value}>{value}</td>))}
                </tr>))}
            </tbody>
        </table>
    </>
    )
}
export default PlayerTable