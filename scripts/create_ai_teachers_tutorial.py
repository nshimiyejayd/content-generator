from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.models.tutorial import Scene, Tutorial


def main() -> None:
    tutorial_id = str(uuid4())
    created_at = datetime.now(timezone.utc).isoformat()

    scenes_spec = [
        (
            "Introduction – Why AI Matters in Education",
            70,
            (
                "Hey everyone, welcome back to TechWithDamas. I'm Damas, and today "
                "we're diving into one of the most practical shifts happening in "
                "classrooms right now: artificial intelligence for teachers. If you "
                "have ever ended a school day exhausted, still staring at a stack of "
                "grading, unfinished lesson plans, and emails you meant to answer, "
                "this video is for you. AI is not here to replace teachers. Used well, "
                "it can protect your time, reduce burnout, and help you focus on the "
                "part of the job that actually changes lives: teaching students. Over "
                "the next twenty minutes, I'll walk you through real classroom "
                "problems, concrete AI workflows, and responsible ways to adopt these "
                "tools without losing your professional judgment. Let's get into it."
            ),
            (
                "Teacher welcoming viewers in a bright modern classroom with laptop, "
                "whiteboard, and students learning in soft focus background"
            ),
            "teacher classroom introduction laptop whiteboard education technology",
        ),
        (
            "Challenges Teachers Face Today",
            65,
            (
                "Let's start with reality. Teaching has always been demanding, but "
                "today's teachers are asked to do more than ever. You plan lessons, "
                "differentiate for mixed ability levels, manage behavior, communicate "
                "with parents, track attendance, prepare for inspections, support "
                "students with special needs, and somehow stay energized for every "
                "class. Many teachers work evenings and weekends just to stay afloat. "
                "The challenge is not a lack of passion. The challenge is that too much "
                "of the job has become invisible administrative load sitting on top of "
                "the teaching itself. When every hour is packed, even excellent "
                "educators struggle to give students the attention they deserve."
            ),
            (
                "Stressed teacher at desk surrounded by papers lesson plans laptop "
                "and sticky notes in classroom after school"
            ),
            "stressed teacher paperwork laptop classroom desk evening",
        ),
        (
            "The Hidden Cost of Administrative Work",
            65,
            (
                "Administrative work has a hidden cost. Every hour spent formatting "
                "worksheets, rewriting rubrics, entering marks, chasing missing "
                "assignments, or rewriting the same feedback comment is an hour stolen "
                "from lesson creativity and student relationships. Over a term, those "
                "hours add up to days. Over a career, they add up to burnout. Schools "
                "often measure teaching quality by classroom outcomes, yet they "
                "underestimate how much behind-the-scenes paperwork drains teacher "
                "capacity. This is why AI matters. Not as a shiny gadget, but as a way "
                "to reclaim time that should belong to teaching, mentoring, and "
                "thoughtful instructional design."
            ),
            (
                "Close-up of teacher hands sorting stacks of student papers forms and "
                "report cards on wooden desk"
            ),
            "teacher hands grading papers administrative forms desk",
        ),
        (
            "How AI Saves Teachers Time",
            70,
            (
                "So how does AI actually save teachers time? Think of it as a fast "
                "drafting assistant that never gets tired. You still decide the "
                "learning goals, the tone, and the final quality. AI helps with first "
                "drafts: lesson outlines, quiz questions, differentiated examples, "
                "parent email templates, and feedback comments. Instead of staring at "
                "a blank page for twenty minutes, you can generate a solid starting "
                "point in seconds, then refine it with your professional expertise. "
                "The win is not perfection on the first try. The win is speed to a "
                "usable draft. When teachers move from blank page to editable draft "
                "quickly, they get hours back each week."
            ),
            (
                "Teacher smiling while using AI tools on laptop in classroom setting "
                "with modern education technology"
            ),
            "teacher using laptop AI technology classroom productivity",
        ),
        (
            "AI-Powered Lesson Planning",
            70,
            (
                "Lesson planning is one of the highest-leverage places to use AI. "
                "Imagine you need a sixty-minute lesson on fractions for mixed-ability "
                "grade six students. You can ask an AI tool for a clear objective, a "
                "warm-up activity, guided practice, independent work, and an exit "
                "ticket. Then you customize it for your students, your curriculum "
                "standards, and your classroom culture. AI can also suggest scaffolds "
                "for struggling learners and stretch tasks for advanced students. You "
                "remain the instructional designer. AI becomes your planning partner "
                "that helps you generate options faster so you can spend more energy "
                "on delivery and student engagement."
            ),
            (
                "Teacher planning lessons on laptop with curriculum notebook sticky "
                "notes and colorful educational materials"
            ),
            "teacher lesson planning laptop notebook curriculum materials",
        ),
        (
            "Creating Assessments in Minutes",
            65,
            (
                "Assessments used to take a long time to design well. With AI, you can "
                "create quizzes, short-answer prompts, project rubrics, and practice "
                "worksheets in minutes. The key is to give clear instructions: topic, "
                "grade level, difficulty, number of questions, and the skills you want "
                "to measure. Then review every item for accuracy, bias, and alignment "
                "with what you actually taught. AI is excellent at generating variety "
                "quickly, including multiple versions of the same assessment for "
                "different classes. That means less time building from scratch and more "
                "time checking that your assessments truly measure learning."
            ),
            (
                "Teacher creating digital quiz assessment on laptop with tablet and "
                "printed test papers nearby"
            ),
            "teacher creating quiz assessment laptop tablet classroom",
        ),
        (
            "Automatic Grading",
            60,
            (
                "Automatic grading is where many teachers feel the biggest relief. For "
                "objective tasks like multiple choice, true or false, or fill-in-the-"
                "blank, AI-powered platforms can mark work instantly and sync results "
                "into your gradebook. Even for short written responses, AI can suggest "
                "a provisional score based on a rubric you define. You still review "
                "edge cases and final decisions, especially for writing quality and "
                "original thinking. But instead of spending an entire evening clicking "
                "through fifty nearly identical answers, you supervise the process and "
                "intervene where human judgment matters most."
            ),
            (
                "Laptop screen showing automated grading dashboard with score charts "
                "while teacher reviews results"
            ),
            "automated grading dashboard laptop teacher reviewing scores",
        ),
        (
            "Instant Feedback for Students",
            65,
            (
                "Students learn faster when feedback is timely. Waiting three days for "
                "marks often means the learning moment has already passed. AI can "
                "provide instant formative feedback: what was correct, what needs "
                "improvement, and a next-step hint. That does not replace teacher "
                "feedback. It multiplies it. While AI handles routine comments, you can "
                "focus on deeper coaching conversations. Students also gain a safer "
                "practice loop. They can attempt, receive guidance, revise, and try "
                "again without waiting for the next class. Instant feedback turns "
                "assessment from a verdict into a learning process."
            ),
            (
                "Student receiving instant digital feedback on tablet while teacher "
                "supports peers in classroom"
            ),
            "student tablet instant feedback classroom learning",
        ),
        (
            "Identifying Struggling Students with Analytics",
            65,
            (
                "One of the quiet superpowers of AI in education is pattern "
                "recognition. Learning platforms can highlight students who are "
                "slipping before a major test disaster. Maybe a student is slow on "
                "foundational skills, skipping practice, or inconsistently performing "
                "across topics. Analytics dashboards can surface those signals early. "
                "For teachers, that means less guesswork and earlier intervention. "
                "Instead of discovering a problem at report-card time, you can spot "
                "risk in week three and respond with tutoring, scaffolds, or a parent "
                "check-in. AI does not label students. It helps you notice who needs "
                "support sooner."
            ),
            (
                "Teacher analyzing student performance analytics charts on computer "
                "screen in quiet classroom"
            ),
            "teacher student analytics dashboard charts computer classroom",
        ),
        (
            "Personalized Learning Paths",
            70,
            (
                "Every classroom has students at different levels, yet traditional "
                "lessons often move at one pace. Personalized learning paths use AI to "
                "adapt practice to each learner. A student who masters a concept can "
                "move ahead to richer challenges. A student who is stuck can receive "
                "simpler examples, visual explanations, or extra practice before "
                "advancing. This is differentiation at scale. You still set the "
                "destination and the standards. AI helps vary the route. When "
                "personalization works, fewer students are bored, fewer are lost, and "
                "more students experience the right level of productive struggle."
            ),
            (
                "Diverse students learning with laptops and headphones on personalized "
                "digital lessons in modern classroom"
            ),
            "students personalized learning laptops classroom diverse",
        ),
        (
            "Monitoring Student Progress",
            60,
            (
                "Monitoring progress used to mean spreadsheets, binders, and late "
                "nights. AI-supported tools can track mastery over time across skills, "
                "assignments, and standards. You can see growth trends, not just one-"
                "off scores. That helps you celebrate improvement, adjust pacing, and "
                "communicate clearly with families. Progress monitoring also supports "
                "professional reflection. When you see which lessons produce strong "
                "gains and which do not, you can refine your teaching with evidence. "
                "The goal is not surveillance. The goal is visibility, so instruction "
                "becomes more responsive and fair."
            ),
            (
                "Progress tracking board and laptop showing student growth charts with "
                "teacher reviewing learning goals"
            ),
            "student progress tracking charts laptop teacher classroom",
        ),
        (
            "Reducing Teacher Burnout",
            65,
            (
                "Teacher burnout is not a personal failure. It is often a systems "
                "problem: too many demands and too little recoverable time. AI cannot "
                "fix school culture alone, but it can shrink the workload that pushes "
                "teachers past their limit. When planning, grading, and feedback take "
                "less time, evenings open up again. Weekends become rest instead of "
                "catch-up. That matters for retention. Schools cannot keep great "
                "teachers if the job is unsustainable. Using AI thoughtfully is one "
                "practical way to protect teacher wellbeing while protecting "
                "instructional quality."
            ),
            (
                "Relaxed teacher enjoying coffee break outdoors after school looking "
                "relieved and hopeful"
            ),
            "teacher coffee break outdoors relaxed wellbeing after school",
        ),
        (
            "More Time for Real Teaching",
            60,
            (
                "When admin load drops, something powerful happens: teachers get time "
                "back for real teaching. That means richer discussions, better "
                "questioning, more demonstrations, and more live coaching during "
                "practice. It means preparing materials that spark curiosity instead of "
                "rushing through the minimum viable lesson. AI handles drafting and "
                "sorting. You handle inspiration, explanation, and human connection. "
                "The classroom becomes less about surviving the checklist and more "
                "about creating learning moments students remember."
            ),
            (
                "Engaged teacher leading interactive lesson with students raising hands "
                "in lively classroom"
            ),
            "teacher leading interactive classroom discussion students engaged",
        ),
        (
            "More Meaningful Student Support",
            65,
            (
                "Students do not just need content. They need relationships, "
                "encouragement, and timely help. AI can free teachers to provide that "
                "support. Instead of spending lunch marking papers, you can mentor a "
                "struggling learner, check in on wellbeing, or run a small-group "
                "intervention. Meaningful support is hard to scale when every minute is "
                "consumed by paperwork. By automating routine tasks, AI helps restore "
                "the human side of teaching: noticing a quiet student, celebrating "
                "growth, and building trust. Technology serves the relationship, not "
                "the other way around."
            ),
            (
                "Teacher mentoring one student at desk with caring conversation while "
                "class works independently"
            ),
            "teacher mentoring student one on one classroom support",
        ),
        (
            "Real Classroom Example",
            75,
            (
                "Here is a real-world style example. A middle school science teacher "
                "needs a lesson on ecosystems, a ten-question formative quiz, and "
                "feedback comments for a writing exit ticket. On Monday morning, she "
                "uses AI to draft the lesson outline and quiz in under ten minutes, "
                "then edits for curriculum fit. During class, students complete the "
                "quiz digitally and receive instant practice feedback. After school, AI "
                "suggests rubric-based comments on exit tickets while she reviews and "
                "personalizes notes for five students who need deeper support. What "
                "used to take four hours now takes about ninety minutes, and the "
                "quality of student intervention actually improves because she has time "
                "left for the humans who need her most."
            ),
            (
                "Science classroom with teacher and students using laptops for digital "
                "lesson quiz and ecosystem project"
            ),
            "science classroom students laptops digital lesson quiz",
        ),
        (
            "Common Myths About AI in Education",
            70,
            (
                "Let's clear up common myths. Myth one: AI will replace teachers. No. "
                "Teaching requires empathy, ethics, classroom leadership, and "
                "contextual judgment that tools do not have. Myth two: AI always "
                "produces perfect content. Absolutely not. It can hallucinate facts, "
                "miss local curriculum details, or generate generic examples. Myth "
                "three: using AI is cheating for teachers. Professional educators have "
                "always used textbooks, templates, and shared resources. AI is another "
                "productivity layer, and responsible use still requires review. Myth "
                "four: only tech-savvy teachers can benefit. In practice, the best "
                "results come from clear prompts and strong pedagogical thinking, not "
                "coding skills."
            ),
            (
                "Teacher collaborating with AI technology in classroom setting myth "
                "versus reality concept"
            ),
            "teacher AI collaboration classroom technology myths",
        ),
        (
            "Best Practices for Responsible AI Use",
            75,
            (
                "Responsible AI use starts with clear principles. Always review AI "
                "output before it reaches students. Protect student privacy: avoid "
                "pasting sensitive personal data into tools that are not school-"
                "approved. Be transparent with your school about how you use AI in "
                "planning and assessment. Keep your professional voice. AI should sound "
                "like a draft assistant, not the final teacher. Use AI for speed, then "
                "apply your expertise for accuracy, inclusion, and cultural relevance. "
                "And set boundaries. AI is helpful, but over-automation can flatten "
                "learning. Keep students thinking, writing, discussing, and creating. "
                "The best practice is simple: AI drafts, teachers decide."
            ),
            (
                "Teacher carefully reviewing AI generated lesson content on laptop with "
                "privacy and checklist notes"
            ),
            "teacher reviewing AI content laptop privacy checklist classroom",
        ),
        (
            "The Future of AI in Schools",
            65,
            (
                "The future of AI in schools will likely be quieter and more practical "
                "than the hype suggests. We will see better tutoring support, smarter "
                "analytics, multimodal lessons with text and visuals, and "
                "administrative systems that finally reduce friction. The schools that "
                "win will not be the ones with the most tools. They will be the ones "
                "that train teachers well, protect data, and keep pedagogy at the "
                "center. AI will become infrastructure, like projectors and learning "
                "management systems. The differentiator will remain great teaching, "
                "amplified by technology that respects teacher time and student dignity."
            ),
            (
                "Futuristic modern school hallway with students and interactive digital "
                "learning screens soft daylight"
            ),
            "futuristic school students digital learning screens hallway",
        ),
        (
            "Call to Action for Teachers",
            60,
            (
                "Here is your call to action. This week, pick one painful workflow: "
                "lesson planning, quiz creation, or feedback comments. Use an approved "
                "AI tool to draft that one task, then refine it carefully. Measure the "
                "time you save. Share what worked with a colleague. Start small, stay "
                "ethical, and build confidence through practice. You do not need to "
                "transform your entire teaching system overnight. You need one win that "
                "proves your time can be protected. If enough teachers do that, "
                "classrooms become more sustainable and students get more of what they "
                "need most: present, energized educators."
            ),
            (
                "Motivated teacher closing laptop with determination checklist and "
                "classroom goals on whiteboard"
            ),
            "motivated teacher call to action classroom checklist whiteboard",
        ),
        (
            "Conclusion",
            70,
            (
                "So let's wrap up. AI matters in education because teachers are "
                "overloaded, administrative work is costly, and students need timely "
                "support. AI can accelerate planning, assessment, grading, feedback, "
                "and personalization, while giving teachers more room for real teaching "
                "and meaningful relationships. Used responsibly, it reduces burnout "
                "without replacing the human heart of education. If this video helped "
                "you, like it, subscribe to TechWithDamas, and share it with a teacher "
                "who needs time back. I'm Damas, and I'll see you in the next one. Keep "
                "teaching with purpose, and use technology to serve your students."
            ),
            (
                "Host thanking viewers in classroom studio setup with warm lighting "
                "laptop and education backdrop"
            ),
            "teacher host conclusion classroom subscribe thank you laptop",
        ),
    ]

    scenes: list[Scene] = []
    for title, duration, narration, visual_prompt, optimized_prompt in scenes_spec:
        scenes.append(
            Scene(
                title=title,
                duration=duration,
                narration=" ".join(narration.split()),
                visual_prompt=visual_prompt,
                optimized_prompt=optimized_prompt,
                image_path=None,
                image_paths=[],
                image_status=None,
            )
        )

    tutorial = Tutorial(
        id=tutorial_id,
        title=(
            "AI for Teachers: Save Time, Reduce Burnout, "
            "and Transform Your Classroom"
        ),
        topic="AI in Education for Teachers",
        level="general",
        duration_minutes=21,
        scenes=scenes,
        created_at=created_at,
    )

    out_dir = Path("app/storage/tutorials") / tutorial_id
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "tutorial.json"
    out_path.write_text(
        json.dumps(tutorial.model_dump(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    words = sum(len(scene.narration.split()) for scene in scenes)
    seconds = sum(scene.duration for scene in scenes)
    print(f"id={tutorial_id}")
    print(f"scenes={len(scenes)}")
    print(f"words={words}")
    print(f"planned_seconds={seconds}")
    print(f"planned_minutes={round(seconds / 60, 1)}")
    print(f"path={out_path}")


if __name__ == "__main__":
    main()
