const $ = id => document.getElementById(id);

let connected = false;
let reading = false;
let answers = [];
let seen = new Set();
let liveChatId = null;

let pollTimer = null;
let pollDelay = 5000;
let polling = false;

function draw() {
    ["A", "B", "C", "D"].forEach((a, index) => {
        document.querySelectorAll("#counts div")[index]
        .innerHTML = a + " <strong>" +
        answers.filter(x => x.a === a).length +
        "</strong>";
    });
}

function showMessage(message) {
    $("msg").textContent = message;
}

// CONNECT TO YOUTUBE

$("connect").onclick = async () => {

    const url = $("url").value.trim();

    if (!url) {
        showMessage("YouTube Live URL डालें।");
        return;
    }

    $("connect").disabled = true;
    showMessage("Connecting to YouTube...");

    try {

        const response = await fetch("/connect", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ url })
        });

        const data = await response.json();

        if (!data.success) {
            throw new Error(data.message);
        }

        connected = true;
        liveChatId = data.live_chat_id;

        $("badge").textContent = "YOUTUBE CONNECTED";

        showMessage("Connected: " + data.video_title);

        $("start").disabled = false;

    } catch (error) {

        showMessage("Connection Error: " + error.message);

    } finally {

        $("connect").disabled = false;
    }
};

// START CHAT READING

$("start").onclick = async () => {

    if (!connected || reading) return;

    try {

        const response = await fetch("/start-reading", {
            method: "POST"
        });

        const data = await response.json();

        if (!data.success) {
            throw new Error(data.message);
        }

        reading = true;

        $("state").textContent = "CHAT READING: STARTED";

        $("start").disabled = true;
        $("stop").disabled = false;

        showMessage("Reading YouTube Live Chat...");

        pollChat();

    } catch (error) {

        showMessage("Start Error: " + error.message);
    }
};

// READ LIVE CHAT

async function pollChat() {

    if (!reading || polling) return;

    polling = true;

    try {

        const response = await fetch("/read-chat");
        const data = await response.json();

        if (!data.success) {
            throw new Error(data.message);
        }

        pollDelay = Math.max(
            Number(data.polling_interval) || 5000,
            1000
        );

        data.messages.forEach(message => {

            const answer = message.text.trim().toUpperCase();

            if (!["A", "B", "C", "D"].includes(answer)) {
                return;
            }

            const studentId = message.channel_id;

            if (!studentId || seen.has(studentId)) {
                return;
            }

            seen.add(studentId);

            answers.push({
                id: studentId,
                name: message.name,
                a: answer
            });

        });

        draw();

    } catch (error) {

        showMessage("Chat Error: " + error.message);

    } finally {

        polling = false;

        if (reading) {
            pollTimer = setTimeout(pollChat, pollDelay);
        }
    }
}

// STOP CHAT READING

$("stop").onclick = async () => {

    reading = false;

    clearTimeout(pollTimer);

    $("state").textContent = "CHAT READING: STOPPED";

    $("start").disabled = !connected;
    $("stop").disabled = true;

    try {
        await fetch("/stop-reading", {
            method: "POST"
        });
    } catch (error) {
        showMessage("Stop request failed.");
    }
};

// CORRECT ANSWER AND RANKING

document.querySelectorAll("[data-a]").forEach(button => {

    button.onclick = () => {

        const correct = button.dataset.a;

        const winners = answers
            .filter(x => x.a === correct)
            .slice(0, Number($("top").value));

        $("result").textContent =
            "Correct Answer: " + correct +
            " | " + winners.length + " Correct Responses";

        $("winners").innerHTML = winners.length
            ? winners.map((x, i) =>
                "<li>" + (i + 1) + ". " +
                x.name + " — " + x.a + "</li>"
              ).join("")
            : "<li>इस विकल्प का कोई सही जवाब नहीं मिला।</li>";

        document.querySelectorAll("[data-a]").forEach(b => {
            b.classList.toggle("selected", b === button);
        });
    };
});

// RESET QUESTION

$("reset").onclick = () => {

    answers = [];
    seen.clear();

    draw();

    $("winners").innerHTML =
        "<li>Ranking यहाँ दिखाई देगी।</li>";

    $("result").textContent =
        "Question complete होने पर सही विकल्प चुनें।";

    document.querySelectorAll("[data-a]").forEach(b => {
        b.classList.remove("selected");
    });

    showMessage("Question reset. अब अगले प्रश्न के जवाब गिने जा सकते हैं।");
};

// DEMO DATA

$("demo").onclick = () => {

    answers = [];
    seen.clear();

    const demo = [
        ["Amit", "C"],
        ["Riya", "A"],
        ["Rahul", "C"],
        ["Suman", "B"],
        ["Neha", "C"],
        ["Arjun", "D"],
        ["Pooja", "C"],
        ["Kabir", "C"]
    ];

    demo.forEach(([name, answer], index) => {

        answers.push({
            id: "demo_" + index,
            name,
            a: answer
        });

        seen.add("demo_" + index);
    });

    draw();

    $("result").textContent =
        "Demo data loaded. सही विकल्प चुनें।";
};

draw();