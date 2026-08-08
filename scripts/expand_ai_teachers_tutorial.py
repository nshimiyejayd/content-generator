"""Expand AI-for-teachers tutorial narrations to ~3800-4200 words."""

from __future__ import annotations

import json
from pathlib import Path

from app.models.tutorial import Scene, Tutorial

TUTORIAL_ID = "1ce58423-2f77-4196-b257-871dad47452d"


def main() -> None:
    path = Path("app/storage/tutorials") / TUTORIAL_ID / "tutorial.json"
    data = json.loads(path.read_text(encoding="utf-8"))

    expanded = {
        "Introduction - Why AI Matters in Education": (
            75,
            (
                "Hey everyone, welcome back to TechWithDamas. I'm Damas, and today "
                "we're diving into one of the most practical shifts happening in "
                "classrooms right now: artificial intelligence for teachers. If you "
                "have ever ended a school day exhausted, still staring at a stack of "
                "grading, unfinished lesson plans, and emails you meant to answer, "
                "this video is for you. Across schools everywhere, educators are being "
                "asked to deliver personalized learning, track endless data, and stay "
                "emotionally present for every student. That is a beautiful mission, "
                "but it is also unsustainable without better systems. AI is not here "
                "to replace teachers. Used well, it can protect your time, reduce "
                "burnout, and help you focus on the part of the job that actually "
                "changes lives: teaching students. Over the next twenty minutes, I'll "
                "walk you through real classroom problems, concrete AI workflows for "
                "planning and assessment, and responsible ways to adopt these tools "
                "without losing your professional judgment. If you are a teacher, "
                "coach, or school leader, stay with me. Let's get into it."
            ),
            (
                "Teacher welcoming viewers in a bright modern classroom with laptop, "
                "whiteboard, and students learning in soft focus background"
            ),
            "teacher classroom introduction laptop whiteboard education technology",
        ),
        "Challenges Teachers Face Today": (
            70,
            (
                "Let's start with reality. Teaching has always been demanding, but "
                "today's teachers are asked to do more than ever. You plan lessons, "
                "differentiate for mixed ability levels, manage behavior, communicate "
                "with parents, track attendance, prepare for inspections, support "
                "students with special needs, and somehow stay energized for every "
                "class. On top of that, many teachers manage digital platforms, "
                "upload resources, document interventions, and respond to messages "
                "long after the final bell. The challenge is not a lack of passion. "
                "The challenge is that too much of the job has become invisible "
                "administrative load sitting on top of the teaching itself. When every "
                "hour is packed, even excellent educators struggle to give students "
                "the attention they deserve. Understanding this pressure is the first "
                "step toward using AI as a practical relief tool, not another task on "
                "an already overloaded checklist."
            ),
            (
                "Stressed teacher at desk surrounded by papers lesson plans laptop "
                "and sticky notes in classroom after school"
            ),
            "stressed teacher paperwork laptop classroom desk evening",
        ),
        "The Hidden Cost of Administrative Work": (
            70,
            (
                "Administrative work has a hidden cost that schools often underestimate. "
                "Every hour spent formatting worksheets, rewriting rubrics, entering "
                "marks, chasing missing assignments, or rewriting the same feedback "
                "comment is an hour stolen from lesson creativity and student "
                "relationships. Over a term, those hours add up to days. Over a career, "
                "they add up to burnout, attrition, and talented teachers leaving the "
                "profession. Behind every late-night marking session is a teacher who "
                "wanted to design a better experiment, prepare a richer discussion, or "
                "simply rest enough to teach with energy tomorrow. This is why AI "
                "matters. Not as a shiny gadget, and not as a replacement for pedagogy, "
                "but as a way to reclaim time that should belong to teaching, mentoring, "
                "and thoughtful instructional design. If we reduce the paperwork tax on "
                "teachers, students feel the difference immediately."
            ),
            (
                "Close-up of teacher hands sorting stacks of student papers forms and "
                "report cards on wooden desk"
            ),
            "teacher hands grading papers administrative forms desk",
        ),
        "How AI Saves Teachers Time": (
            75,
            (
                "So how does AI actually save teachers time in a realistic week? Think "
                "of it as a fast drafting assistant that never gets tired. You still "
                "decide the learning goals, the tone, and the final quality. AI helps "
                "with first drafts: lesson outlines, quiz questions, differentiated "
                "examples, parent email templates, behavior reflection prompts, and "
                "feedback comments. Instead of staring at a blank page for twenty "
                "minutes, you can generate a solid starting point in seconds, then "
                "refine it with your professional expertise. That shift from blank page "
                "to editable draft is where the time savings live. Teachers do not need "
                "AI to be perfect. They need AI to be fast, flexible, and easy to "
                "correct. When you combine clear prompting with strong classroom "
                "judgment, you can recover hours each week and reinvest them into "
                "preparation quality and student support."
            ),
            (
                "Teacher smiling while using AI tools on laptop in classroom setting "
                "with modern education technology"
            ),
            "teacher using laptop AI technology classroom productivity",
        ),
        "AI-Powered Lesson Planning": (
            75,
            (
                "Lesson planning is one of the highest-leverage places to use AI. "
                "Imagine you need a sixty-minute lesson on fractions for mixed-ability "
                "grade six students. You can ask an AI tool for a clear objective, a "
                "warm-up activity, guided practice, independent work, and an exit "
                "ticket. Then you customize it for your students, your curriculum "
                "standards, and your classroom culture. AI can also suggest scaffolds "
                "for struggling learners, stretch tasks for advanced students, and "
                "alternative explanations using visuals or real-world examples. You "
                "remain the instructional designer. AI becomes your planning partner "
                "that helps you generate options faster so you can spend more energy on "
                "delivery, pacing, and engagement. The best AI lesson plans are never "
                "copied blindly. They are drafted quickly, then shaped by a teacher who "
                "knows the room."
            ),
            (
                "Teacher planning lessons on laptop with curriculum notebook sticky "
                "notes and colorful educational materials"
            ),
            "teacher lesson planning laptop notebook curriculum materials",
        ),
        "Creating Assessments in Minutes": (
            70,
            (
                "Assessments used to take a long time to design well. With AI, you can "
                "create quizzes, short-answer prompts, project rubrics, and practice "
                "worksheets in minutes. The key is to give clear instructions: topic, "
                "grade level, difficulty, number of questions, and the skills you want "
                "to measure. Then review every item for accuracy, bias, clarity, and "
                "alignment with what you actually taught. AI is excellent at generating "
                "variety quickly, including multiple versions of the same assessment for "
                "different classes or makeup tests. It can also help you build rubrics "
                "with measurable criteria instead of vague language. That means less "
                "time building from scratch and more time checking that your assessments "
                "truly measure learning, not just completion."
            ),
            (
                "Teacher creating digital quiz assessment on laptop with tablet and "
                "printed test papers nearby"
            ),
            "teacher creating quiz assessment laptop tablet classroom",
        ),
        "Automatic Grading": (
            65,
            (
                "Automatic grading is where many teachers feel the biggest relief. For "
                "objective tasks like multiple choice, true or false, matching, or "
                "fill-in-the-blank, AI-powered platforms can mark work instantly and "
                "sync results into your gradebook. Even for short written responses, AI "
                "can suggest a provisional score based on a rubric you define, then "
                "flag uncertain answers for human review. You still own edge cases and "
                "final decisions, especially for writing quality, creativity, and "
                "original thinking. But instead of spending an entire evening clicking "
                "through fifty nearly identical answers, you supervise the process and "
                "intervene where human judgment matters most. That is not laziness. That "
                "is smart prioritization of teacher expertise."
            ),
            (
                "Laptop screen showing automated grading dashboard with score charts "
                "while teacher reviews results"
            ),
            "automated grading dashboard laptop teacher reviewing scores",
        ),
        "Instant Feedback for Students": (
            70,
            (
                "Students learn faster when feedback is timely. Waiting three days for "
                "marks often means the learning moment has already passed. AI can "
                "provide instant formative feedback: what was correct, what needs "
                "improvement, and a next-step hint. That does not replace teacher "
                "feedback. It multiplies it. While AI handles routine comments, you can "
                "focus on deeper coaching conversations about reasoning, confidence, and "
                "study habits. Students also gain a safer practice loop. They can "
                "attempt, receive guidance, revise, and try again without waiting for "
                "the next class. Instant feedback turns assessment from a final verdict "
                "into an active learning process, and that shift can dramatically "
                "improve motivation and mastery over a term."
            ),
            (
                "Student receiving instant digital feedback on tablet while teacher "
                "supports peers in classroom"
            ),
            "student tablet instant feedback classroom learning",
        ),
        "Identifying Struggling Students with Analytics": (
            70,
            (
                "One of the quiet superpowers of AI in education is pattern "
                "recognition. Learning platforms can highlight students who are "
                "slipping before a major test disaster. Maybe a student is slow on "
                "foundational skills, skipping practice sets, guessing repeatedly, or "
                "performing inconsistently across topics. Analytics dashboards can "
                "surface those signals early in a visual way teachers can act on. For "
                "educators, that means less guesswork and earlier intervention. Instead "
                "of discovering a problem at report-card time, you can spot risk in "
                "week three and respond with tutoring, scaffolds, peer support, or a "
                "parent check-in. AI does not label students as failures. Used well, it "
                "helps you notice who needs support sooner, while there is still time "
                "to change the trajectory."
            ),
            (
                "Teacher analyzing student performance analytics charts on computer "
                "screen in quiet classroom"
            ),
            "teacher student analytics dashboard charts computer classroom",
        ),
        "Personalized Learning Paths": (
            75,
            (
                "Every classroom has students at different levels, yet traditional "
                "lessons often move at one pace. Personalized learning paths use AI to "
                "adapt practice to each learner. A student who masters a concept can "
                "move ahead to richer challenges. A student who is stuck can receive "
                "simpler examples, visual explanations, or extra practice before "
                "advancing. This is differentiation at scale, something teachers have "
                "always wanted but rarely had time to build by hand for thirty students. "
                "You still set the destination and the standards. AI helps vary the "
                "route. When personalization works, fewer students are bored, fewer are "
                "lost, and more students experience the right level of productive "
                "struggle. That balance is where real learning confidence grows."
            ),
            (
                "Diverse students learning with laptops and headphones on personalized "
                "digital lessons in modern classroom"
            ),
            "students personalized learning laptops classroom diverse",
        ),
        "Monitoring Student Progress": (
            65,
            (
                "Monitoring progress used to mean spreadsheets, binders, and late "
                "nights. AI-supported tools can track mastery over time across skills, "
                "assignments, and standards. You can see growth trends, not just one-"
                "off scores from a single test day. That helps you celebrate "
                "improvement, adjust pacing, regroup students thoughtfully, and "
                "communicate clearly with families. Progress monitoring also supports "
                "professional reflection. When you see which lessons produce strong "
                "gains and which do not, you can refine your teaching with evidence "
                "instead of guesswork. The goal is not surveillance. The goal is "
                "visibility, so instruction becomes more responsive, fair, and focused "
                "on what students still need to learn."
            ),
            (
                "Progress tracking board and laptop showing student growth charts with "
                "teacher reviewing learning goals"
            ),
            "student progress tracking charts laptop teacher classroom",
        ),
        "Reducing Teacher Burnout": (
            70,
            (
                "Teacher burnout is not a personal failure. It is often a systems "
                "problem: too many demands and too little recoverable time. AI cannot "
                "fix school culture alone, but it can shrink the workload that pushes "
                "teachers past their limit. When planning, grading, and feedback take "
                "less time, evenings open up again. Weekends become rest instead of "
                "catch-up. That matters for retention, morale, and classroom climate. "
                "Schools cannot keep great teachers if the job is unsustainable, and "
                "students cannot thrive if their teachers are constantly depleted. Using "
                "AI thoughtfully is one practical way to protect teacher wellbeing while "
                "protecting instructional quality. Less exhaustion does not mean lower "
                "standards. It means more capacity to meet them."
            ),
            (
                "Relaxed teacher enjoying coffee break outdoors after school looking "
                "relieved and hopeful"
            ),
            "teacher coffee break outdoors relaxed wellbeing after school",
        ),
        "More Time for Real Teaching": (
            65,
            (
                "When admin load drops, something powerful happens: teachers get time "
                "back for real teaching. That means richer discussions, better "
                "questioning, more demonstrations, and more live coaching during "
                "practice. It means preparing materials that spark curiosity instead of "
                "rushing through the minimum viable lesson. AI handles drafting and "
                "sorting. You handle inspiration, explanation, humor, and human "
                "connection. The classroom becomes less about surviving the checklist "
                "and more about creating learning moments students remember. If you have "
                "ever wished for one more hour to refine a lesson or run an extra "
                "example, this is where AI can quietly give that hour back."
            ),
            (
                "Engaged teacher leading interactive lesson with students raising hands "
                "in lively classroom"
            ),
            "teacher leading interactive classroom discussion students engaged",
        ),
        "More Meaningful Student Support": (
            70,
            (
                "Students do not just need content. They need relationships, "
                "encouragement, and timely help. AI can free teachers to provide that "
                "support. Instead of spending lunch marking papers, you can mentor a "
                "struggling learner, check in on wellbeing, or run a small-group "
                "intervention. Meaningful support is hard to scale when every minute is "
                "consumed by paperwork. By automating routine tasks, AI helps restore "
                "the human side of teaching: noticing a quiet student, celebrating "
                "growth, repairing confidence after failure, and building trust. "
                "Technology should serve the relationship, not the other way around. "
                "The best AI-enabled classroom still feels deeply human."
            ),
            (
                "Teacher mentoring one student at desk with caring conversation while "
                "class works independently"
            ),
            "teacher mentoring student one on one classroom support",
        ),
        "Real Classroom Example": (
            80,
            (
                "Here is a real-world style example. A middle school science teacher "
                "needs a lesson on ecosystems, a ten-question formative quiz, and "
                "feedback comments for a writing exit ticket. On Monday morning, she "
                "uses AI to draft the lesson outline and quiz in under ten minutes, "
                "then edits for curriculum fit and local examples. During class, "
                "students complete the quiz digitally and receive instant practice "
                "feedback while she circulates and coaches. After school, AI suggests "
                "rubric-based comments on exit tickets while she reviews and "
                "personalizes notes for five students who need deeper support. What "
                "used to take four hours now takes about ninety minutes. Importantly, "
                "the quality of intervention improves because she still has energy left "
                "for the humans who need her most. That is the practical promise of AI "
                "in a real teaching week."
            ),
            (
                "Science classroom with teacher and students using laptops for digital "
                "lesson quiz and ecosystem project"
            ),
            "science classroom students laptops digital lesson quiz",
        ),
        "Common Myths About AI in Education": (
            75,
            (
                "Let's clear up common myths. Myth one: AI will replace teachers. No. "
                "Teaching requires empathy, ethics, classroom leadership, and "
                "contextual judgment that tools do not have. Myth two: AI always "
                "produces perfect content. Absolutely not. It can hallucinate facts, "
                "miss local curriculum details, or generate generic examples that do "
                "not fit your students. Myth three: using AI is cheating for teachers. "
                "Professional educators have always used textbooks, templates, and "
                "shared resources. AI is another productivity layer, and responsible "
                "use still requires review. Myth four: only tech-savvy teachers can "
                "benefit. In practice, the best results come from clear prompts and "
                "strong pedagogical thinking, not coding skills. Understanding these "
                "myths helps schools adopt AI with confidence instead of fear."
            ),
            (
                "Teacher collaborating with AI technology in classroom setting myth "
                "versus reality concept"
            ),
            "teacher AI collaboration classroom technology myths",
        ),
        "Best Practices for Responsible AI Use": (
            80,
            (
                "Responsible AI use starts with clear principles. Always review AI "
                "output before it reaches students. Protect student privacy: avoid "
                "pasting sensitive personal data into tools that are not school-"
                "approved. Be transparent with your school about how you use AI in "
                "planning and assessment. Keep your professional voice. AI should sound "
                "like a draft assistant, not the final teacher. Use AI for speed, then "
                "apply your expertise for accuracy, inclusion, and cultural relevance. "
                "Set boundaries too. Over-automation can flatten learning if students "
                "stop thinking for themselves. Keep learners writing, discussing, "
                "creating, and reflecting. And document what works so your team can "
                "improve together. The best practice is simple and powerful: AI drafts, "
                "teachers decide."
            ),
            (
                "Teacher carefully reviewing AI generated lesson content on laptop with "
                "privacy and checklist notes"
            ),
            "teacher reviewing AI content laptop privacy checklist classroom",
        ),
        "The Future of AI in Schools": (
            70,
            (
                "The future of AI in schools will likely be quieter and more practical "
                "than the hype suggests. We will see better tutoring support, smarter "
                "analytics, multimodal lessons with text and visuals, and "
                "administrative systems that finally reduce friction. Adaptive practice "
                "will become more precise, and teacher dashboards will become easier to "
                "act on. The schools that win will not be the ones with the most tools. "
                "They will be the ones that train teachers well, protect data, and keep "
                "pedagogy at the center. AI will become infrastructure, like projectors "
                "and learning management systems. The differentiator will remain great "
                "teaching, amplified by technology that respects teacher time and "
                "student dignity."
            ),
            (
                "Futuristic modern school hallway with students and interactive digital "
                "learning screens soft daylight"
            ),
            "futuristic school students digital learning screens hallway",
        ),
        "Call to Action for Teachers": (
            65,
            (
                "Here is your call to action. This week, pick one painful workflow: "
                "lesson planning, quiz creation, or feedback comments. Use an approved "
                "AI tool to draft that one task, then refine it carefully. Measure the "
                "time you save. Share what worked with a colleague. Start small, stay "
                "ethical, and build confidence through practice. You do not need to "
                "transform your entire teaching system overnight. You need one win that "
                "proves your time can be protected. If enough teachers do that, "
                "classrooms become more sustainable and students get more of what they "
                "need most: present, energized educators who still have capacity to "
                "care. Your first experiment this week can start that shift."
            ),
            (
                "Motivated teacher closing laptop with determination checklist and "
                "classroom goals on whiteboard"
            ),
            "motivated teacher call to action classroom checklist whiteboard",
        ),
        "Conclusion": (
            75,
            (
                "So let's wrap up. AI matters in education because teachers are "
                "overloaded, administrative work is costly, and students need timely "
                "support. AI can accelerate planning, assessment, grading, feedback, "
                "and personalization, while giving teachers more room for real teaching "
                "and meaningful relationships. Used responsibly, it reduces burnout "
                "without replacing the human heart of education. The future belongs to "
                "teachers who combine strong pedagogy with smart tools. If this video "
                "helped you, like it, subscribe to TechWithDamas, and share it with a "
                "teacher who needs time back. I'm Damas, and I'll see you in the next "
                "one. Keep teaching with purpose, and use technology to serve your "
                "students."
            ),
            (
                "Host thanking viewers in classroom studio setup with warm lighting "
                "laptop and education backdrop"
            ),
            "teacher host conclusion classroom subscribe thank you laptop",
        ),
    }

    scenes: list[Scene] = []
    titles = list(expanded.keys())
    for index, old in enumerate(data["scenes"]):
        title = titles[index]
        duration, narration, visual_prompt, optimized_prompt = expanded[title]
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
        id=data["id"],
        title=data["title"],
        topic=data["topic"],
        level=data["level"],
        duration_minutes=22,
        scenes=scenes,
        created_at=data["created_at"],
    )
    path.write_text(
        json.dumps(tutorial.model_dump(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    words = sum(len(s.narration.split()) for s in scenes)
    seconds = sum(s.duration for s in scenes)
    print(f"updated={path}")
    print(f"scenes={len(scenes)}")
    print(f"words={words}")
    print(f"planned_minutes={round(seconds / 60, 1)}")


if __name__ == "__main__":
    main()
