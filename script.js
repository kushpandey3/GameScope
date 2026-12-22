const link = "http://127.0.0.1:8000";
async function getPlayerInfo(playerID){
    try {
        const response = await fetch(link+"/playerStats/"+playerID);
        const data = await response.json();
        const table = document.getElementById("player_games");
        table.replaceChildren();
        const tHead = table.createTHead();
        const headRow = tHead.insertRow();
        const statCats = ["MIN", "PTS", "REB", "AST", "STL", "BLK", "TO", "PF", "OREB", "DREB", "FG", "FGA", "3P", "3PA", "FT", "FTA", "+/-"];
        statCats.forEach((k)=>{
            const th = document.createElement("th")
            th.textContent = k;
            headRow.appendChild(th);
        });
        data.forEach((game) => {
            const tr = table.insertRow();
            Object.values(game).forEach((value)=> {
                const td = document.createElement("td")
                td.textContent = value;
                tr.appendChild(td);
            })
        });
        //fix this error indicator
        if(data.length==0){
            alert("Player has no games in 2026-2027");
        }
    } catch (error) {
        console.error("Error fetching data:", error);
    }
}

const nameText = document.getElementById("search_name");
nameText.addEventListener('input', () => {searchPlayer(nameText.value)});

async function searchPlayer(name){
    const response = await fetch(link+"/searchPlayer/"+encodeURIComponent(name));
    const data = await response.json();
    const dropdownArea = document.getElementById("name_dropdown");
    dropdownArea.replaceChildren();
    data.forEach((player)=>{
        const currOpt = document.createElement("button");
        currOpt.innerHTML = player[1] + " " + player[2];
        currOpt.value = player[0];
        currOpt.addEventListener('click', () => {getPlayerInfo(currOpt.value)});
        dropdownArea.appendChild(currOpt);
    })
} 