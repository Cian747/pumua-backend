
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from practices.models import PracticeCategory, Technique


PRACTICES = {
    "calm-and-relaxation": [
        {
            "name": "Equal Breathing",
            "description": "A gentle breathing exercise that uses an even inhale and exhale to establish a comfortable rhythm.",
            "duration_minutes": 5,
            "timing_pattern": {
                "inhale_seconds": 4,
                "hold_seconds": 0,
                "exhale_seconds": 4,
                "cycles": "Repeat comfortably"
            },
            "instructions": [
                "Sit comfortably and relax your shoulders.",
                "Breathe in gently through your nose for approximately four seconds.",
                "Breathe out gently for approximately four seconds.",
                "Continue at a comfortable pace without forcing your breath.",
                "Return to normal breathing when you finish."
            ]
        },
        {
            "name": "Extended Exhale",
            "description": "A gentle breathing practice with a slightly longer exhale than inhale.",
            "duration_minutes": 5,
            "timing_pattern": {
                "inhale_seconds": 4,
                "hold_seconds": 0,
                "exhale_seconds": 6,
                "cycles": "Repeat comfortably"
            },
            "instructions": [
                "Find a comfortable seated or lying position.",
                "Breathe in gently for approximately four seconds.",
                "Exhale slowly for approximately six seconds.",
                "Keep your breathing relaxed and natural.",
                "Return to normal breathing if the rhythm feels uncomfortable."
            ]
        },
        {
            "name": "Gentle Diaphragmatic Breathing",
            "description": "Develop awareness of comfortable breathing using the diaphragm.",
            "duration_minutes": 5,
            "timing_pattern": {
                "inhale_seconds": 4,
                "hold_seconds": 0,
                "exhale_seconds": 5,
                "cycles": "Repeat comfortably"
            },
            "instructions": [
                "Lie down or sit with your back comfortably supported.",
                "Place one hand on your chest and another on your abdomen.",
                "Breathe gently and notice your abdomen moving naturally.",
                "Allow your chest and shoulders to remain relaxed.",
                "Continue without forcing deeper breaths."
            ]
        }
    ],

    "better-sleep": [
        {
            "name": "Bedtime Slow Breathing",
            "description": "A gentle breathing routine designed to accompany a quiet bedtime wind-down.",
            "duration_minutes": 10,
            "timing_pattern": {
                "inhale_seconds": 4,
                "hold_seconds": 0,
                "exhale_seconds": 6,
                "cycles": "Repeat comfortably"
            },
            "instructions": [
                "Lie comfortably in your usual sleeping position.",
                "Relax your jaw, shoulders and hands.",
                "Breathe in gently for approximately four seconds.",
                "Breathe out slowly for approximately six seconds.",
                "Allow your breathing to return to its natural rhythm."
            ]
        },
        {
            "name": "Restful Natural Breathing",
            "description": "A simple exercise that encourages awareness of natural breathing before sleep.",
            "duration_minutes": 5,
            "timing_pattern": {
                "inhale_seconds": 0,
                "hold_seconds": 0,
                "exhale_seconds": 0,
                "cycles": "Natural breathing"
            },
            "instructions": [
                "Lie down in a comfortable position.",
                "Close your eyes if that feels comfortable.",
                "Notice the natural movement of your breathing.",
                "Avoid changing or controlling your breathing.",
                "Gently return your attention to your breath when distracted."
            ]
        },
        {
            "name": "Relaxing Breath Awareness",
            "description": "Combine comfortable breathing with a gradual release of physical tension.",
            "duration_minutes": 10,
            "timing_pattern": {
                "inhale_seconds": 4,
                "hold_seconds": 0,
                "exhale_seconds": 5,
                "cycles": "Repeat comfortably"
            },
            "instructions": [
                "Settle into a comfortable position.",
                "Notice any tension in your face and shoulders.",
                "Breathe in gently and relax your body.",
                "Breathe out slowly while allowing your muscles to soften.",
                "Continue comfortably and finish with natural breathing."
            ]
        }
    ],

    "focus-and-energy": [
        {
            "name": "Steady Focus Breathing",
            "description": "Use a consistent breathing rhythm as an anchor for attention.",
            "duration_minutes": 5,
            "timing_pattern": {
                "inhale_seconds": 4,
                "hold_seconds": 0,
                "exhale_seconds": 4,
                "cycles": "Repeat comfortably"
            },
            "instructions": [
                "Sit upright with your shoulders relaxed.",
                "Breathe in gently and count to four.",
                "Breathe out gently and count to four.",
                "Keep your attention on the breathing rhythm.",
                "When distracted, calmly return your attention to breathing."
            ]
        },
        {
            "name": "Mindful Breath Counting",
            "description": "Use breath counting to practise sustained attention.",
            "duration_minutes": 5,
            "timing_pattern": {
                "inhale_seconds": 0,
                "hold_seconds": 0,
                "exhale_seconds": 0,
                "cycles": "Count each natural breath"
            },
            "instructions": [
                "Sit comfortably and breathe naturally.",
                "Count one at the end of your first exhale.",
                "Continue counting each completed breath up to ten.",
                "Start again at one when you reach ten.",
                "If you lose count, simply begin again."
            ]
        },
        {
            "name": "Gentle Morning Breathing",
            "description": "A comfortable breathing routine to help establish a mindful morning practice.",
            "duration_minutes": 5,
            "timing_pattern": {
                "inhale_seconds": 3,
                "hold_seconds": 0,
                "exhale_seconds": 3,
                "cycles": "Repeat comfortably"
            },
            "instructions": [
                "Sit comfortably with your back supported.",
                "Breathe in gently for approximately three seconds.",
                "Breathe out gently for approximately three seconds.",
                "Maintain a relaxed and comfortable rhythm.",
                "Finish by returning to natural breathing."
            ]
        }
    ],

    "stress-and-anxiety-relief": [
        {
            "name": "Comfortable Slow Breathing",
            "description": "A gentle paced breathing exercise for moments when you want to slow down.",
            "duration_minutes": 5,
            "timing_pattern": {
                "inhale_seconds": 3,
                "hold_seconds": 0,
                "exhale_seconds": 5,
                "cycles": "Repeat comfortably"
            },
            "instructions": [
                "Find a comfortable position.",
                "Relax your shoulders and jaw.",
                "Breathe in gently for approximately three seconds.",
                "Breathe out slowly for approximately five seconds.",
                "Return to natural breathing whenever needed."
            ]
        },
        {
            "name": "Grounding Through Breathing",
            "description": "Use natural breathing and attention to the present moment as a grounding exercise.",
            "duration_minutes": 5,
            "timing_pattern": {
                "inhale_seconds": 0,
                "hold_seconds": 0,
                "exhale_seconds": 0,
                "cycles": "Natural breathing"
            },
            "instructions": [
                "Sit somewhere comfortable and notice your surroundings.",
                "Feel your feet resting against the floor.",
                "Notice the natural movement of your breathing.",
                "Count five comfortable breaths.",
                "Bring your attention back to the room around you."
            ]
        },
        {
            "name": "Tension Release Breathing",
            "description": "Pair comfortable breathing with awareness of areas where tension is held.",
            "duration_minutes": 5,
            "timing_pattern": {
                "inhale_seconds": 4,
                "hold_seconds": 0,
                "exhale_seconds": 5,
                "cycles": "Repeat comfortably"
            },
            "instructions": [
                "Sit or lie down comfortably.",
                "Notice tension in your shoulders, hands and face.",
                "Breathe in gently without lifting your shoulders.",
                "Breathe out slowly and allow your muscles to relax.",
                "Repeat without forcing the breath."
            ]
        }
    ],

    "breath-control": [
        {
            "name": "Diaphragmatic Awareness",
            "description": "Practise noticing the natural movement of the diaphragm during breathing.",
            "duration_minutes": 10,
            "timing_pattern": {
                "inhale_seconds": 0,
                "hold_seconds": 0,
                "exhale_seconds": 0,
                "cycles": "Natural breathing"
            },
            "instructions": [
                "Sit or lie comfortably.",
                "Place one hand on your abdomen.",
                "Breathe naturally and notice the abdomen moving.",
                "Keep your shoulders relaxed.",
                "Continue without deliberately taking deeper breaths."
            ]
        },
        {
            "name": "Gentle Nasal Breathing",
            "description": "Build awareness of comfortable breathing through the nose.",
            "duration_minutes": 5,
            "timing_pattern": {
                "inhale_seconds": 0,
                "hold_seconds": 0,
                "exhale_seconds": 0,
                "cycles": "Natural breathing"
            },
            "instructions": [
                "Sit in a comfortable position.",
                "If your nose is clear and comfortable, breathe gently through it.",
                "Notice the sensation of air moving in and out.",
                "Keep the breathing quiet and relaxed.",
                "Return to your normal breathing whenever necessary."
            ]
        },
        {
            "name": "Comfortable Paced Breathing",
            "description": "Practise maintaining a consistent breathing rhythm without straining.",
            "duration_minutes": 10,
            "timing_pattern": {
                "inhale_seconds": 4,
                "hold_seconds": 0,
                "exhale_seconds": 4,
                "cycles": "Repeat comfortably"
            },
            "instructions": [
                "Sit upright in a comfortable position.",
                "Breathe in gently for approximately four seconds.",
                "Breathe out gently for approximately four seconds.",
                "Maintain a steady and relaxed rhythm.",
                "Finish by returning to your normal breathing pattern."
            ]
        }
    ]
}


class Command(BaseCommand):
    help = "Populate Breath Connection with initial breathing techniques."

    @transaction.atomic
    def handle(self, *args, **options):
        categories = {
            category.slug: category
            for category in PracticeCategory.objects.filter(
                slug__in=PRACTICES.keys()
            )
        }

        missing = set(PRACTICES.keys()) - set(categories.keys())

        if missing:
            raise CommandError(
                f"Missing practice categories: {', '.join(sorted(missing))}"
            )

        created_count = 0
        updated_count = 0

        for slug, techniques in PRACTICES.items():
            category = categories[slug]

            for item in techniques:
                _, created = Technique.objects.update_or_create(
                    category=category,
                    name=item["name"],
                    defaults={
                        "description": item["description"],
                        "duration_minutes": item["duration_minutes"],
                        "timing_pattern": item["timing_pattern"],
                        "instructions": item["instructions"],
                        "is_active": True,
                    }
                )

                if created:
                    created_count += 1
                else:
                    updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Practice seeding complete. "
                f"Created: {created_count}, Updated: {updated_count}"
            )
        )
