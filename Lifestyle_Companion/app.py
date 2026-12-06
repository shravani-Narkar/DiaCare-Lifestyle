import streamlit.components.v1 as components
from pathlib import Path
import streamlit as st


# ---------------- IMAGE FOLDERS ----------------

BASE_DIR = Path(__file__).parent
ASSETS_DIR = BASE_DIR / "assests"
FOOD_DIR = ASSETS_DIR / "food"


# ---------------- IMAGE DISPLAY FUNCTION ----------------

def show_image(filename, title, caption=""):

    st.subheader(title)

    # Check both possible image locations
    possible_paths = [
        ASSETS_DIR / filename,
        FOOD_DIR / filename
    ]

    image_path = next(
        (path for path in possible_paths if path.is_file()),
        None
    )

    if image_path:
        st.image(str(image_path), width="stretch")
    else:
        st.error(
            f"Image not found: {filename}. "
            "Please check its name inside the assests folder."
        )

    if caption:
        st.caption(caption)


# ---------------- MAIN RENDER FUNCTION ----------------

def render():

    # Page styling
    st.markdown("""
    <style>
    .block-container {
        max-width: 1450px;
        padding-top: 1.5rem;
    }

    h1, h2, h3 {
        color: #7556A5 !important;
    }

    div[data-testid="stTabs"] button {
        font-size: 17px;
        font-weight: 650;
    }
    </style>
    """, unsafe_allow_html=True)

    # Main heading
    st.title("💜 Lifestyle & Stress Companion")
    st.caption("Eat well, stay active and live a balanced life.")

    # Three main tabs
    food_tab, exercise_tab, games_tab = st.tabs([
        "🥗 Food",
        "🧘 Exercise",
        "🎮 Games"
    ])

    # ==================================================
    # FOOD TAB
    # ==================================================

    with food_tab:

        show_image(
            "lifestyle_dashboard_reference.webp",
            "# Lifestyle Dashboard Planning Example",
            "A sample structure of planning and Tips of Lifestyle."
        )

        show_image(
            "food_guide_01_low_sugar_fruits.webp",
            "🍓 1. Low Sugar Fruits Food List",
            "A visual reference for fruit choices. Portion size matters."
        )

        show_image(
            "food_guide_02_sample_day_and_portions.webp",
            "🍽️ 2. Sample Daily Meal Plan & Portion Guide",
            "Example Indian meals and typical serving portions."
        )

        show_image(
            "food_guide_03_one_week_meal_plan.webp",
            "📅 3. One-Week Meal Plan",
            "Illustrative weekly meal ideas. Individual needs may vary."
        )

        show_image(
            "food_guide_04_low_sugar_fruits_chart.webp",
            "🍎 4. Fruit Choices Reference Chart",
            "Choose whole fruits and pay attention to serving sizes."
        )

        show_image(
            "food_guide_05_glycemic_index_chart.webp",
            "📊 5. Glycemic Index Food Chart",
            "GI varies with food variety, processing and preparation."
        )

        st.info(
            "These charts are educational references, not personalised "
            "diet prescriptions. Follow your healthcare professional's advice."
        )

    # ==================================================
    # EXERCISE TAB
    # ==================================================

    with exercise_tab:

        st.markdown("## 🧘 Yoga & Exercise for Diabetes Wellness")

        st.write(
            "Explore these yoga pose guides and breathing exercises "
            "as part of a balanced, active lifestyle."
        )

        st.info(
            "These posters are for general educational guidance. "
            "Start gently, avoid poses that cause discomfort, and "
            "consult your healthcare professional before beginning "
            "a new exercise routine."
        )

        #1.What Precautions Should Diabetic Patients Take Before Practising Yoga?
        show_image(
            "yoga_diabetes_03.webp",
            "What Precautions Should Diabetic Patients Take Before Practising Yoga?",
            "A few small habits keep the practice safe, and they take less than five minutes. Before you step onto the mat:"
        )

        #2. 10 Yoga Asanas for Diabetes at a Glance
        show_image(
            "yoga_diabetes_01.webp",
            "🌿 8 Yoga Asanas for Diabetes at a Glance"
        )

        show_image(
            "yoga_diabetes_04.webp",
            "🌿 10 Yoga Asanas for Diabetes at a Glance in Table"
        )

        #3. Which Are the Best Yoga Asanas for Diabetes?
        show_image(
            "yoga_diabetes_05.webp",
            "Which Are the Best Yoga Asanas for Diabetes?"
        )

        #4. How Often and at What Time Should You Practise Yoga for Diabetes?
        show_image(
            "yoga_diabetes_06.webp",
            "How Often and at What Time Should You Practise Yoga for Diabetes?"
        )
        
    # ==================================================
    # GAMES TAB - DIACARE MINI GAME ARCADE
    # ==================================================

    with games_tab:

        st.markdown("## 🎮 DiaCare Mini Game Arcade")

        st.write(
            "Take a quick break, challenge your reflexes, "
            "release some stress and have fun!"
        )

        game = st.selectbox(
            "Choose your game",
            [
                "Gratitude Journal",
                "⚡ Sugar Rush: Beat the Spike",
                "💥 Stress Smash",
                "🏃 Gluco-Quest"
            ],
            key="lifestyle_game"
        )

        # --------------------------------------------------
        # GRATITUDE JOURNAL - KEEP EXISTING FUNCTIONALITY
        # --------------------------------------------------

        if game == "Gratitude Journal":

            st.subheader("💜 Your Gratitude Corner")

            entry = st.text_area(
                "What made you smile today?",
                placeholder="Write something positive about your day..."
            )

            if st.button("Save Reflection"):

                if entry.strip():
                    st.success("Your reflection is noted 💜")
                else:
                    st.warning("Write something first.")

        # --------------------------------------------------
        # SUGAR RUSH: BEAT THE SPIKE
        # --------------------------------------------------

        elif game == "⚡ Sugar Rush: Beat the Spike":

            st.subheader("⚡ SUGAR RUSH")
            st.caption(
                "30 seconds. Test your reflexes and build your combo!"
            )

            st.info(
                "Tap supportive lifestyle choices to score points. "
                "Avoid distractions. This is a reflex game, not a "
                "blood-glucose prediction or food-rating tool."
            )

            components.html("""
            <html>
            <head>
            <style>
            body {
                background: linear-gradient(135deg,#21133f,#542b79);
                color: white;
                font-family: Arial;
                text-align: center;
                border-radius: 18px;
                padding: 12px;
            }

            .score {
                font-size: 25px;
                font-weight: bold;
                margin: 12px;
            }

            #arena {
                background: #ffffff18;
                border: 2px solid #c9a8ff;
                border-radius: 16px;
                min-height: 300px;
                position: relative;
                overflow: hidden;
                margin: 12px auto;
            }

            .item {
                position: absolute;
                font-size: 35px;
                border: none;
                border-radius: 14px;
                padding: 8px;
                background: #ffffff25;
                cursor: pointer;
            }

            .start {
                background: #d8b4fe;
                color: #30134b;
                border: none;
                border-radius: 25px;
                padding: 12px 25px;
                font-size: 17px;
                font-weight: bold;
                cursor: pointer;
            }

            #message {
                font-size: 17px;
                min-height: 28px;
                color: #ffe6a7;
            }
            </style>
            </head>

            <body>

            <h2>⚡ BEAT THE SPIKE!</h2>

            <div class="score">
                Score: <span id="score">0</span>
                &nbsp; | &nbsp;
                Time: <span id="time">30</span>s
            </div>

            <div id="message">Ready for the challenge?</div>

            <button class="start" onclick="startGame()">
                START GAME 🚀
            </button>

            <div id="arena"></div>

            <script>
            let score = 0;
            let time = 30;
            let combo = 0;
            let timer;
            let spawner;
            let playing = false;

            const good = ["💧","🚶","🥗","😴","🧘","🍎"];
            const distraction = ["📱","⏰","💻","😵","🛋️"];

            function startGame() {

                clearInterval(timer);
                clearInterval(spawner);

                score = 0;
                time = 30;
                combo = 0;
                playing = true;

                document.getElementById("score").innerText = score;
                document.getElementById("time").innerText = time;
                document.getElementById("message").innerText =
                    "Tap the supportive choices! 🔥";

                const arena = document.getElementById("arena");
                arena.innerHTML = "";

                spawnItem();

                spawner = setInterval(() => {
                    if (playing) spawnItem();
                }, 750);

                timer = setInterval(() => {

                    time--;

                    document.getElementById("time").innerText = time;

                    if (time === 15) {
                        document.getElementById("message").innerText =
                            "🔥 INSANE MODE ACTIVATED!";
                    }

                    if (time <= 0) endGame();

                }, 1000);
            }

            function spawnItem() {

                if (!playing) return;

                const arena = document.getElementById("arena");

                const isGood = Math.random() > 0.4;

                const choices = isGood ? good : distraction;

                const emoji = choices[
                    Math.floor(Math.random() * choices.length)
                ];

                const item = document.createElement("button");
                item.className = "item";
                item.innerText = emoji;

                item.style.left =
                    Math.random() * Math.max(0, arena.clientWidth - 65) + "px";

                item.style.top =
                    Math.random() * Math.max(0, arena.clientHeight - 65) + "px";

                item.onclick = function() {

                    if (!playing) return;

                    if (isGood) {
                        combo++;
                        score += 10 + Math.min(combo, 10) * 2;

                        document.getElementById("message").innerText =
                            "🔥 " + combo + "x COMBO!";
                    } else {
                        combo = 0;
                        score = Math.max(0, score - 5);

                        document.getElementById("message").innerText =
                            "Oops! Combo lost!";
                    }

                    document.getElementById("score").innerText = score;

                    item.remove();
                };

                arena.appendChild(item);

                setTimeout(() => item.remove(), 1600);
            }

            function endGame() {

                playing = false;

                clearInterval(timer);
                clearInterval(spawner);

                document.getElementById("arena").innerHTML = "";

                document.getElementById("message").innerText =
                    "🏆 GAME OVER! Final Score: " + score;
            }
            </script>

            </body>
            </html>
            """, height=510, scrolling=False)

        # --------------------------------------------------
        # STRESS SMASH
        # --------------------------------------------------

        elif game == "💥 Stress Smash":

            st.subheader("💥 STRESS SMASH")

            st.caption(
                "30 seconds to smash virtual stress objects, "
                "followed by a breathing reset."
            )

            st.info(
                "Smash only on screen! This is a playful activity, "
                "not a replacement for professional stress support."
            )

            components.html("""
            <html>
            <head>
            <style>
            body {
                background: linear-gradient(135deg,#321344,#713d87);
                color: white;
                font-family: Arial;
                text-align: center;
                padding: 12px;
            }

            #arena {
                height: 290px;
                background: #ffffff18;
                border: 2px solid #e4b5ff;
                border-radius: 18px;
                position: relative;
                overflow: hidden;
                margin: 12px 0;
            }

            .stress {
                position: absolute;
                font-size: 18px;
                background: #ffcfdf;
                color: #391c4d;
                border: none;
                border-radius: 20px;
                padding: 12px;
                cursor: pointer;
                font-weight: bold;
            }

            button.start {
                background: #e6c4ff;
                color: #361448;
                border: none;
                padding: 12px 24px;
                border-radius: 24px;
                font-weight: bold;
                font-size: 16px;
            }

            #score {
                font-size: 24px;
                font-weight: bold;
            }

            #breath {
                font-size: 28px;
                font-weight: bold;
                color: #ffe2a9;
                min-height: 70px;
            }
            </style>
            </head>

            <body>

            <h2>😤 SMASH YOUR STRESS!</h2>

            <div id="score">Score: 0 | Time: 30s</div>

            <p id="message">Ready to release some virtual stress?</p>

            <button class="start" onclick="startGame()">
                START SMASHING 💥
            </button>

            <div id="arena"></div>

            <div id="breath"></div>

            <script>
            let score = 0;
            let time = 30;
            let timer;
            let spawner;
            let playing = false;

            const objects = [
                "💻 DEADLINE",
                "📚 EXAM",
                "📱 NOTIFICATIONS",
                "😵 OVERTHINKING",
                "☕ MONDAY",
                "📖 HOMEWORK"
            ];

            function updateScore() {
                document.getElementById("score").innerText =
                    "Score: " + score + " | Time: " + time + "s";
            }

            function spawn() {

                if (!playing) return;

                const arena = document.getElementById("arena");

                const item = document.createElement("button");
                item.className = "stress";

                item.innerText =
                    objects[Math.floor(Math.random() * objects.length)];

                item.style.left =
                    Math.random() * Math.max(0, arena.clientWidth - 145) + "px";

                item.style.top =
                    Math.random() * Math.max(0, arena.clientHeight - 55) + "px";

                item.onclick = function() {

                    if (!playing) return;

                    score += 10;

                    updateScore();

                    item.innerText = "💥 POP!";

                    item.disabled = true;

                    setTimeout(() => item.remove(), 180);
                };

                arena.appendChild(item);

                setTimeout(() => item.remove(), 1700);
            }

            function startGame() {

                clearInterval(timer);
                clearInterval(spawner);

                score = 0;
                time = 30;
                playing = true;

                document.getElementById("arena").innerHTML = "";
                document.getElementById("breath").innerText = "";

                document.getElementById("message").innerText =
                    "SMASH AS MANY AS YOU CAN!";

                updateScore();

                spawn();

                spawner = setInterval(spawn, 650);

                timer = setInterval(() => {

                    time--;
                    updateScore();

                    if (time <= 0) {

                        playing = false;

                        clearInterval(timer);
                        clearInterval(spawner);

                        document.getElementById("arena").innerHTML = "";

                        document.getElementById("message").innerText =
                            "💥 SMASH COMPLETE! Score: " + score;

                        breathingChallenge();
                    }

                }, 1000);
            }

            function breathingChallenge() {

                let remaining = 10;

                const phases = [
                    {name:"🌿 INHALE", duration:4},
                    {name:"✨ HOLD", duration:2},
                    {name:"🌸 EXHALE", duration:4}
                ];

                let phaseIndex = 0;
                let phaseRemaining = phases[0].duration;

                document.getElementById("message").innerText =
                    "STOP. BREATHE. RESET.";

                function updateBreathing() {

                    if (remaining <= 0) {
                        clearInterval(breathTimer);

                        document.getElementById("breath").innerText =
                            "💜 WELL DONE! YOU COMPLETED YOUR RESET!";

                        return;
                    }

                    const phase = phases[phaseIndex];

                    document.getElementById("breath").innerText =
                        phase.name + " " + phaseRemaining;

                    remaining--;
                    phaseRemaining--;

                    if (phaseRemaining <= 0) {
                        phaseIndex++;
                        if (phaseIndex < phases.length) {
                            phaseRemaining = phases[phaseIndex].duration;
                        }
                    }
                }

                updateBreathing();

                const breathTimer = setInterval(() => {

                    if (remaining <= 0) {
                        clearInterval(breathTimer);
                        return;
                    }

                    updateBreathing();

                }, 1000);
            }
            </script>

            </body>
            </html>
            """, height=510, scrolling=False)

        # --------------------------------------------------
        # GLUCO-QUEST
        # --------------------------------------------------

        elif game == "🏃 Gluco-Quest":

            st.subheader("🏃 GLUCO-QUEST")

            st.caption(
                "Survive for 60 seconds. Dodge obstacles and collect power-ups!"
            )

            st.info(
                "This is a fictional arcade game. Its obstacles and "
                "power-ups do not represent actual glucose changes."
            )

            components.html("""
            <html>
            <head>
            <style>
            body {
                background: linear-gradient(135deg,#15254b,#334f85);
                color: white;
                font-family: Arial;
                text-align: center;
                padding: 10px;
            }

            canvas {
                background: linear-gradient(#b9d8ff,#e8eaff);
                border-radius: 15px;
                width: 100%;
                max-width: 570px;
                display: block;
                margin: 12px auto;
                border: 3px solid white;
            }

            button {
                background: #c9b2ff;
                color: #241344;
                border: none;
                border-radius: 16px;
                padding: 12px 22px;
                font-weight: bold;
                margin: 5px;
                cursor: pointer;
                font-size: 17px;
            }

            #status {
                font-size: 20px;
                font-weight: bold;
            }
            </style>
            </head>

            <body>

            <h2>🏃 GLUCO-QUEST</h2>

            <div id="status">60 seconds | Score: 0</div>

            <p>Use ⬅️ ➡️ or the buttons to move.</p>

            <button onclick="startGame()">START QUEST 🚀</button>

            <canvas id="game" width="570" height="300"></canvas>

            <button onpointerdown="moveLeft=true"
                    onpointerup="moveLeft=false"
                    onpointerleave="moveLeft=false">⬅️ LEFT</button>

            <button onpointerdown="moveRight=true"
                    onpointerup="moveRight=false"
                    onpointerleave="moveRight=false">RIGHT ➡️</button>

            <script>

            const canvas = document.getElementById("game");
            const ctx = canvas.getContext("2d");

            let player;
            let obstacles;
            let score;
            let time;
            let playing = false;
            let moveLeft = false;
            let moveRight = false;
            let lastSpawn = 0;
            let lastTime = 0;
            let animation;

            const bad = ["🍩","🥤","😰","🛋️","☁️"];
            const good = ["💧","🥗","🚶","🧘","😴"];

            function reset() {

                player = {
                    x: 270,
                    y: 235,
                    size: 36
                };

                obstacles = [];
                score = 0;
                time = 60;
                lastSpawn = 0;
                lastTime = Date.now();

                updateStatus();
            }

            function updateStatus() {
                document.getElementById("status").innerText =
                    time + " seconds | Score: " + score;
            }

            function startGame() {

                cancelAnimationFrame(animation);

                reset();

                playing = true;

                animation = requestAnimationFrame(loop);
            }

            function spawnObject() {

                const isPower = Math.random() > 0.55;

                const choices = isPower ? good : bad;

                obstacles.push({
                    x: 25 + Math.random() * 510,
                    y: -35,
                    emoji: choices[Math.floor(Math.random() * choices.length)],
                    good: isPower
                });
            }

            function draw() {

                ctx.clearRect(0,0,canvas.width,canvas.height);

                ctx.fillStyle = "#ffffff";
                ctx.fillRect(0,270,570,30);

                ctx.font = "36px Arial";
                ctx.fillText("🏃",player.x,player.y);

                obstacles.forEach(obj => {

                    ctx.font = "30px Arial";
                    ctx.fillText(obj.emoji,obj.x,obj.y);

                });
            }

            function loop() {

                if (!playing) return;

                const now = Date.now();

                if (now - lastTime >= 1000) {
                    time--;
                    lastTime = now;
                    updateStatus();
                }

                if (time <= 0) {
                    finishGame(true);
                    return;
                }

                const speed = time < 30 ? 4 : 2.7;

                if (moveLeft) player.x -= 5;
                if (moveRight) player.x += 5;

                player.x = Math.max(0,Math.min(530,player.x));

                if (now - lastSpawn > Math.max(350,850-time*5)) {
                    spawnObject();
                    lastSpawn = now;
                }

                for (let i = obstacles.length-1; i >= 0; i--) {

                    const obj = obstacles[i];

                    obj.y += speed;

                    const collision =
                        Math.abs(obj.x-player.x) < 34 &&
                        Math.abs(obj.y-player.y+25) < 35;

                    if (collision) {

                        if (obj.good) {
                            score += 10;
                        } else {
                            score = Math.max(0,score-5);
                        }

                        obstacles.splice(i,1);
                        updateStatus();
                        continue;
                    }

                    if (obj.y > 310) {
                        obstacles.splice(i,1);
                    }
                }

                draw();

                animation = requestAnimationFrame(loop);
            }

            function finishGame(survived) {

                playing = false;

                cancelAnimationFrame(animation);

                document.getElementById("status").innerText =
                    (survived ? "🏆 YOU SURVIVED!" : "GAME OVER!") +
                    " Final Score: " + score;

                draw();
            }

            document.addEventListener("keydown", e => {

                if (e.key === "ArrowLeft") moveLeft = true;
                if (e.key === "ArrowRight") moveRight = true;

            });

            document.addEventListener("keyup", e => {

                if (e.key === "ArrowLeft") moveLeft = false;
                if (e.key === "ArrowRight") moveRight = false;

            });

            reset();
            draw();

            </script>

            </body>
            </html>
            """, height=570, scrolling=False)


    st.divider()

    st.caption(
        "DiaCare Lifestyle provides educational support, "
        "not a substitute for personalised medical advice."
    )
