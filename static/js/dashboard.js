const socket = io();

socket.on("update", function(data){

document.getElementById("ear").innerHTML =
data.ear;

document.getElementById("speed").innerHTML =
data.speed;

document.getElementById("phone").innerHTML =
data.phone;

document.getElementById("head").innerHTML =
data.head_down;

document.getElementById("away").innerHTML =
data.looking_away;

let card =
document.getElementById("statusCard");

let text =
document.getElementById("statusText");

card.className =
"status-card " +
data.status.toLowerCase();

text.innerHTML =
data.status;

});
