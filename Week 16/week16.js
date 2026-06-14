function calculateAge(birthYear) {
    const currentYear = 2026;
    return currentYear - birthYear;
}

let age = calculateAge(2011);
console.log(age);

function greet(name) {
    console.log("Xin chào " + name);
}

let result = greet("Leon");

const family = ["Dad", "Mom", "Brother", "Sister"];

let length = family.length;

let member = family[family.length - 1];

let i = 10;

while (i > 0) {
    console.log("The number is " + i);
    i--;
}