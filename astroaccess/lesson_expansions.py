from __future__ import annotations

from typing import Any

from .lesson import Lesson


ExpandedLesson = dict[str, Any]


ASTRO_TOPIC_LIBRARY: list[dict[str, str]] = [
    {
        "title": "Earth",
        "body": "Earth is our home planet. It has land, oceans, air, weather, and living things. We begin many space lessons with Earth because it is the place we know with our bodies.",
        "sensory": "Notice: gravity pulls your body toward Earth, and air touches your skin even when you cannot see it.",
    },
    {
        "title": "The Moon",
        "body": "The Moon is Earth's natural satellite. It is rocky, covered with craters, and bright because it reflects sunlight.",
        "sensory": "Look for shape changes in the Moon slowly, one night at a time.",
    },
    {
        "title": "The Sun",
        "body": "The Sun is the closest star to Earth. It gives us daylight and warmth, and its gravity helps hold the Solar System together.",
        "sensory": "Safety rule: enjoy sunlight, but never stare directly at the Sun.",
    },
    {
        "title": "Mercury",
        "body": "Mercury is the closest planet to the Sun. It is small, rocky, and covered with many craters.",
        "sensory": "Imagine a quiet rocky world with no ocean waves and no trees moving in wind.",
    },
    {
        "title": "Venus",
        "body": "Venus is a rocky planet wrapped in thick clouds. It is very hot at the surface because its atmosphere traps heat.",
        "sensory": "Think of Venus as a bright dot in the sky, not as a safe place to visit.",
    },
    {
        "title": "Mars",
        "body": "Mars is a cold rocky planet with red dust, volcanoes, valleys, and polar ice. Robots have explored its surface.",
        "sensory": "Mars pictures often show rusty red, orange, and brown colors.",
    },
    {
        "title": "Jupiter",
        "body": "Jupiter is the largest planet in the Solar System. It is a gas giant with colorful cloud bands and a huge storm called the Great Red Spot.",
        "sensory": "Look for stripes and swirling patterns when you see a Jupiter picture.",
    },
    {
        "title": "Saturn",
        "body": "Saturn is a gas giant famous for its rings. The rings are made of many icy and rocky pieces.",
        "sensory": "Trace the ring shape with your finger in the air: wide, flat, and around the planet.",
    },
    {
        "title": "Uranus",
        "body": "Uranus is an ice giant with a blue-green color. It rotates on its side compared with most planets.",
        "sensory": "The color can be a calm clue: pale blue-green often means Uranus in classroom images.",
    },
    {
        "title": "Neptune",
        "body": "Neptune is a faraway ice giant. It is deep blue and has powerful winds in its atmosphere.",
        "sensory": "Use the blue color as a memory hook: Neptune is cold, distant, and windy.",
    },
    {
        "title": "Asteroids",
        "body": "Asteroids are rocky objects that orbit the Sun. Many are found in the asteroid belt between Mars and Jupiter.",
        "sensory": "Asteroids can look bumpy, uneven, and potato-shaped instead of perfectly round.",
    },
    {
        "title": "Comets",
        "body": "Comets are icy objects. When a comet gets close to the Sun, some ice changes into gas and dust, making a glowing coma and tail.",
        "sensory": "A comet tail can look soft and stretched, like a long glowing brush mark.",
    },
    {
        "title": "Meteors",
        "body": "A meteor is a streak of light we see when a small space rock burns up in Earth's atmosphere.",
        "sensory": "A meteor is usually quick: notice, blink, and it may be gone.",
    },
    {
        "title": "Stars",
        "body": "Stars are hot glowing balls of gas that make their own light. The Sun is the closest star to Earth.",
        "sensory": "Star colors can be clues: some look reddish, yellowish, white, or bluish.",
    },
    {
        "title": "Constellations",
        "body": "Constellations are patterns people imagine between stars. The stars in a constellation may not be close together in real space.",
        "sensory": "Connect dots gently with your eyes or finger; the pattern is a map tool.",
    },
    {
        "title": "Nebulas",
        "body": "A nebula is a cloud of gas and dust in space. Some nebulas are places where new stars can form.",
        "sensory": "Nebula images can be colorful and soft, so pause and look at one region at a time.",
    },
    {
        "title": "Galaxies",
        "body": "A galaxy is a huge system of stars, gas, dust, and dark matter held together by gravity. The Milky Way is our home galaxy.",
        "sensory": "A spiral galaxy can look like a glowing pinwheel with curved arms.",
    },
    {
        "title": "The Milky Way",
        "body": "The Milky Way is the galaxy that contains our Solar System. We are inside it, so we see it from within.",
        "sensory": "On a dark night, the Milky Way can look like a pale cloudy band across the sky.",
    },
    {
        "title": "Telescopes",
        "body": "Telescopes collect light so we can study objects that are too far away or too faint for our eyes alone.",
        "sensory": "A telescope is a tool for patient looking: point, focus, observe, and record.",
    },
    {
        "title": "Spacecraft And Astronauts",
        "body": "Spacecraft carry tools, cameras, robots, and sometimes people. Astronauts train carefully so they can live and work safely in space.",
        "sensory": "In orbit, astronauts float because they and their spacecraft are falling around Earth together.",
    },
]


EXPANDED_LESSONS: dict[str, ExpandedLesson] = {
    "our-place-in-space": {
        "hook": "You are standing on Earth, but Earth is not alone. It is one home in a much bigger space neighborhood.",
        "big_picture": [
            "Our space address starts with Earth. Earth is a planet with rock, water, air, weather, and living things. When we look up, we are not looking away from our home. We are looking out from it.",
            "The Sun is the bright star at the center of our Solar System. Earth travels around the Sun, and the Moon travels around Earth. That means we are part of a moving system, even when the ground feels still.",
            "The Solar System also includes other planets, moons, asteroids, comets, and dwarf planets. A picture can show them together, but most classroom pictures cannot show the real distances. Space is much roomier than a page.",
        ],
        "steps": [
            {
                "title": "Start with Earth",
                "body": "Earth is our home planet. We study space from here, so Earth is the first landmark in our space map.",
            },
            {
                "title": "Find the Sun",
                "body": "The Sun gives Earth light and warmth. It is a star, and it is the closest star to us.",
            },
            {
                "title": "Add the Moon",
                "body": "The Moon is Earth's natural satellite. It moves around Earth and reflects sunlight.",
            },
            {
                "title": "Zoom out to the Solar System",
                "body": "The Solar System is the Sun and the objects that travel around it. Earth is one planet in that system.",
            },
        ],
        "source_facts": [
            "NASA describes the Solar System as the Sun and the planets, moons, asteroids, comets, and other objects connected to it.",
            "The Sun is the closest star to Earth, so it looks much larger and brighter than night-sky stars.",
            "Planet pictures often use helpful spacing and size tricks. Real space distances are too large to fit neatly on one page.",
        ],
        "activity_title": "Build a human space address",
        "activity_steps": [
            "One student stands for Earth.",
            "Another student stands several steps away as the Sun.",
            "A third student walks slowly around Earth as the Moon.",
            "The class says the address together: Earth, Solar System, Milky Way, Universe.",
        ],
        "misconceptions": [
            ("The Sun is a planet.", "The Sun is a star. Planets travel around stars."),
            ("The Moon makes its own light.", "The Moon reflects sunlight."),
            ("The Solar System ends at Neptune.", "Neptune is the farthest major planet, but smaller icy objects orbit even farther out."),
        ],
        "quiz": [
            "What is our home planet called?",
            "What object is at the center of the Solar System?",
            "What moves around Earth?",
            "Why are Solar System drawings usually not to scale?",
        ],
        "wonder": "If you could place a signpost in space, what would you label first: Earth, the Moon, the Sun, or the whole Solar System?",
    },
    "gravity": {
        "hook": "Gravity is invisible, but it is busy all day. It keeps your feet on the ground and helps planets stay near the Sun.",
        "big_picture": [
            "Gravity is a pull between objects that have mass. You do not need to see gravity to notice what it does. When a ball falls, when your body has weight, and when the Moon stays near Earth, gravity is part of the story.",
            "Earth has a lot of mass, so its gravity pulls objects toward its center. That pull gives us weight and keeps our air close to the planet.",
            "Gravity also works in space. Astronauts can float because they and their spacecraft are falling around Earth together, not because gravity has vanished.",
        ],
        "steps": [
            {
                "title": "Gravity pulls",
                "body": "A pull is a force that brings things closer. Gravity pulls objects with mass toward each other.",
            },
            {
                "title": "More mass means more gravity",
                "body": "Earth pulls strongly because Earth has much more mass than a person, a pencil, or a ball.",
            },
            {
                "title": "Distance matters",
                "body": "Gravity gets weaker when objects are farther apart. It is strongest when objects are close.",
            },
            {
                "title": "Gravity helps make orbits",
                "body": "The Sun pulls on planets, and Earth pulls on the Moon. This pull helps create curved paths called orbits.",
            },
        ],
        "source_facts": [
            "NASA Space Place explains that gravity keeps planets in orbit around the Sun.",
            "NASA Space Place notes that objects with more mass have more gravity, and gravity gets weaker with distance.",
            "Gravity is important on Earth because it helps hold down the atmosphere and the air we breathe.",
        ],
        "activity_title": "Drop, catch, explain",
        "activity_steps": [
            "Hold a soft ball at shoulder height.",
            "Before dropping it, ask: Where will it go?",
            "Drop it safely and watch the path.",
            "Say: Gravity pulled the ball toward Earth.",
            "Now roll the ball sideways and notice that motion and gravity can happen together.",
        ],
        "misconceptions": [
            ("There is no gravity in space.", "Gravity reaches into space. It is why moons, planets, and spacecraft can orbit."),
            ("Heavy things fall because they want to go down.", "Objects fall because gravity pulls them toward Earth."),
            ("Astronauts float because gravity is off.", "Astronauts float because they are in continuous free fall around Earth."),
        ],
        "quiz": [
            "What does gravity do?",
            "Why do objects fall toward Earth?",
            "Does gravity work in space?",
            "How does gravity help the Moon stay near Earth?",
        ],
        "wonder": "If Earth suddenly had less gravity, what everyday thing would feel different first?",
    },
    "moon-phases": {
        "hook": "The Moon is like a space mirror. It does not make its own light, but it can shine sunlight back to us.",
        "big_picture": [
            "The Moon looks different across the month, but the Moon itself is not changing shape. What changes is our view of the sunlit half of the Moon.",
            "The Sun lights one half of the Moon. As the Moon moves around Earth, we see different amounts of that bright half from our place on Earth.",
            "The phase names are a pattern. Waxing means the bright part is growing. Waning means the bright part is shrinking. A full cycle from new Moon to new Moon takes about 29.5 days.",
        ],
        "steps": [
            {
                "title": "New Moon",
                "body": "The side facing Earth is mostly dark, so the Moon is hard to see.",
            },
            {
                "title": "Crescent",
                "body": "A thin curved slice of light appears. Waxing crescent grows; waning crescent shrinks.",
            },
            {
                "title": "Quarter",
                "body": "Half of the Moon's face looks bright. First quarter and third quarter show opposite halves.",
            },
            {
                "title": "Gibbous and Full",
                "body": "Gibbous means more than half is bright. Full Moon means the side facing Earth looks fully lit.",
            },
        ],
        "source_facts": [
            "NASA Space Place lists eight Moon phases: new, waxing crescent, first quarter, waxing gibbous, full, waning gibbous, third quarter, and waning crescent.",
            "NASA Space Place explains that moonlight is sunlight reflected from the Moon's surface.",
            "NASA Space Place gives the phase cycle from one new Moon to the next as about 29.5 days.",
        ],
        "activity_title": "Lamp, ball, and observer model",
        "activity_steps": [
            "Use a lamp as the Sun and a ball as the Moon.",
            "One student stands as Earth and watches the ball.",
            "Move the ball slowly around the student.",
            "Pause four times and name what the student sees: new, quarter, full, quarter.",
        ],
        "misconceptions": [
            ("Earth's shadow causes the normal Moon phases.", "Normal phases happen because we see different parts of the Moon's sunlit half. Earth's shadow causes lunar eclipses, which are special events."),
            ("The Moon disappears at new Moon.", "The Moon is still there; the side facing us is dark."),
            ("The Moon makes moonlight.", "Moonlight is reflected sunlight."),
        ],
        "quiz": [
            "Does the Moon make its own light?",
            "What does waxing mean?",
            "What phase looks fully bright?",
            "Why does the Moon look different during the month?",
        ],
        "wonder": "If you watched the Moon every clear night for one month, what pattern would you draw?",
    },
    "orbits": {
        "hook": "An orbit is not just going in circles. It is motion and gravity working together.",
        "big_picture": [
            "An orbit is the path one object follows around another object. Earth orbits the Sun. The Moon orbits Earth. Many human-made satellites orbit Earth too.",
            "Gravity pulls objects together, but orbiting objects are also moving sideways. The sideways motion keeps the object from falling straight down into the thing pulling it.",
            "Most real orbits are not perfect circles. They are often stretched circles called ellipses, but simple circle drawings are useful when we are first learning.",
        ],
        "steps": [
            {
                "title": "Choose the center object",
                "body": "For Earth, the center object is the Sun. For the Moon, the center object is Earth.",
            },
            {
                "title": "Trace the path",
                "body": "The orbit is the path around that center object.",
            },
            {
                "title": "Add gravity",
                "body": "Gravity pulls the orbiting object inward.",
            },
            {
                "title": "Add motion",
                "body": "The orbiting object also moves forward, so the path curves instead of dropping straight in.",
            },
        ],
        "source_facts": [
            "NASA Solar System Exploration organizes planets, moons, asteroids, and comets by the objects they orbit.",
            "NASA Space Place connects gravity to planets staying in orbit around the Sun.",
            "A year on Earth is the time Earth takes to complete one orbit around the Sun.",
        ],
        "activity_title": "Orbit with a string circle",
        "activity_steps": [
            "Place a marker in the center of a page as the Sun.",
            "Tie a pencil to a string and hold the string at the marker.",
            "Draw a path around the center.",
            "Explain: the string is not gravity, but it helps us imagine an inward pull.",
        ],
        "misconceptions": [
            ("Orbits are always perfect circles.", "Many orbits are ellipses, which are stretched circles."),
            ("Planets move because the Sun pushes them.", "Gravity pulls, and the planets keep moving forward along curved paths."),
            ("The Moon follows Earth only at night.", "The Moon is orbiting Earth all the time."),
        ],
        "quiz": [
            "What is an orbit?",
            "What does Earth orbit?",
            "What does the Moon orbit?",
            "Why do we talk about gravity when we talk about orbits?",
        ],
        "wonder": "Could you design a safe orbit for a satellite that watches weather on Earth?",
    },
    "stars": {
        "hook": "Every star is a faraway Sun-like light, but stars can be different colors, sizes, and ages.",
        "big_picture": [
            "A star is a hot glowing ball of gas. The Sun is the closest star to Earth, which is why it looks huge and bright compared with the tiny dots we see at night.",
            "Stars make their own light. Their light can travel across space for years, centuries, or much longer before it reaches our eyes or a telescope.",
            "Stars are not all the same. Some are bluish, some are white, some are yellow, and some are reddish. Color can give scientists clues about temperature.",
        ],
        "steps": [
            {
                "title": "Stars make light",
                "body": "Unlike the Moon, a star produces its own light.",
            },
            {
                "title": "The Sun is our closest example",
                "body": "We can study the Sun carefully to learn about stars, but we never look at the Sun directly without proper safety equipment.",
            },
            {
                "title": "Distance changes appearance",
                "body": "A star can be enormous but still look tiny because it is very far away.",
            },
            {
                "title": "Color gives clues",
                "body": "Blue-white stars are usually hotter on the surface than red stars. Color is a clue, not just decoration.",
            },
        ],
        "source_facts": [
            "NASA describes stars as major objects of the universe and studies them through missions and observatories.",
            "NASA educational materials connect the Sun to the stars we see at night.",
            "NASA imagery of the Sun shows that a star is active, textured, and changing, not a flat yellow circle.",
        ],
        "activity_title": "Star color sorting",
        "activity_steps": [
            "Give students blue, white, yellow, orange, and red paper dots.",
            "Ask them to sort the dots from hottest-looking to coolest-looking.",
            "Explain that scientists use color and light to learn about star temperature.",
            "Remind students that color is one clue among many.",
        ],
        "misconceptions": [
            ("The Sun is not a star.", "The Sun is a star - it is just much closer than the other stars."),
            ("All stars are the same color.", "Stars can look different colors because their temperatures and properties differ."),
            ("Stars are tiny.", "Stars only look tiny because they are far away."),
        ],
        "quiz": [
            "What is the closest star to Earth?",
            "Do stars make their own light?",
            "Why do faraway stars look small?",
            "What can star color help scientists study?",
        ],
        "wonder": "If you could safely visit a star nursery, what new star question would you ask?",
    },
    "galaxies-and-deep-space": {
        "hook": "A galaxy is a city of stars. Our Sun is one star living inside the Milky Way.",
        "big_picture": [
            "A galaxy is a huge system of stars, gas, dust, and dark matter held together by gravity. Some galaxies are spiral, some are oval-shaped, and some are irregular.",
            "The Milky Way is our home galaxy. NASA describes it as a spiral galaxy with a disk of stars more than 100,000 light-years across. Earth is located along one of its spiral arms.",
            "Deep space is full of galaxies. Telescopes let us see far beyond our Solar System, turning faint light into pictures and data that scientists can study.",
        ],
        "steps": [
            {
                "title": "Start with one star",
                "body": "Our Sun is one star. It feels important to us because it is close, but it is only one star in a galaxy.",
            },
            {
                "title": "Add billions of stars",
                "body": "A galaxy contains enormous numbers of stars plus gas and dust between them.",
            },
            {
                "title": "Find our home galaxy",
                "body": "The Milky Way is the galaxy that contains our Solar System.",
            },
            {
                "title": "Look farther out",
                "body": "Beyond the Milky Way are many other galaxies, galaxy groups, clusters, and huge cosmic structures.",
            },
        ],
        "source_facts": [
            "NASA says galaxies come in shapes such as spiral, elliptical, and irregular.",
            "NASA describes the Milky Way as a spiral galaxy with a disk spanning more than 100,000 light-years.",
            "NASA notes that our Solar System takes about 240 million years to orbit the Milky Way once.",
        ],
        "activity_title": "Make a galaxy map",
        "activity_steps": [
            "Draw a bright oval in the center for the galactic center.",
            "Draw curved arms around the center.",
            "Place a small dot on one arm and label it Sun.",
            "Add dust lanes with soft pencil shading.",
            "Explain that the map is a model, not a perfect photograph.",
        ],
        "misconceptions": [
            ("The Solar System is the same thing as the Milky Way.", "The Solar System is tiny compared with the Milky Way. It is inside the Milky Way."),
            ("A galaxy is only stars.", "Galaxies also contain gas, dust, and dark matter."),
            ("Deep space is empty.", "Deep space contains galaxies, gas, dust, radiation, and large structures."),
        ],
        "quiz": [
            "What is a galaxy?",
            "What is our home galaxy called?",
            "Where is the Sun compared with the Milky Way?",
            "Name one galaxy shape.",
        ],
        "wonder": "If a telescope could send you one postcard from deep space, would you choose a galaxy, a nebula, or a star nursery?",
    },
}


def get_lesson_expansion(lesson: Lesson) -> ExpandedLesson:
    expansion = EXPANDED_LESSONS.get(
        lesson.slug,
        {
            "hook": lesson.summary,
            "big_picture": [lesson.summary],
            "steps": [{"title": block.heading, "body": block.body} for block in lesson.content_blocks],
            "source_facts": [],
            "activity_title": "Try it together",
            "activity_steps": ["Point to the visual.", "Say one thing you notice.", "Ask one question."],
            "misconceptions": [],
            "quiz": ["What is one thing you learned?", "What is one question you still have?"],
            "wonder": "What would you like to explore next?",
        },
    )
    result = dict(expansion)
    result.setdefault("topic_library", ASTRO_TOPIC_LIBRARY)
    return result


def expanded_narration_lines(lesson: Lesson) -> list[str]:
    expansion = get_lesson_expansion(lesson)
    lines: list[str] = [
        f"Welcome to {lesson.title}.",
        expansion["hook"],
    ]
    for paragraph in expansion.get("big_picture", []):
        lines.append(paragraph)
    lines.append("Now let's learn the main steps.")
    for step in expansion.get("steps", []):
        lines.append(f"{step['title']}. {step['body']}")
    if expansion.get("activity_title"):
        lines.append(f"Activity: {expansion['activity_title']}.")
        for item in expansion.get("activity_steps", [])[:4]:
            lines.append(item)
    lines.append("Quick review.")
    for question in expansion.get("quiz", [])[:4]:
        lines.append(question)
    lines.append(expansion.get("wonder", "What would you like to explore next?"))
    return lines
