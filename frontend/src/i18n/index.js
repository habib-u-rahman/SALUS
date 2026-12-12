// Small patient-portal translation helper. Belongs to: Module 7 Patient Portal.

const english = {
  'app.name': 'SALUS',
  'nav.home': 'Home',
  'nav.medicines': 'My medicines',
  'nav.addMedicine': 'Add medicine',
  'nav.reminders': 'Reminders',
  'nav.ask': 'Ask SALUS',
  'nav.family': 'Family',
  'nav.settings': 'Settings',
  'nav.signOut': 'Sign out',
  'footer.medical': 'SALUS gives guidance only. Always talk to your doctor before changing or stopping any medicine.',
  'language.switch': 'English',
  'home.greeting': 'Good morning',
  'home.warningCount': 'medicine combination needs attention',
  'home.seeDetails': 'See details',
  'home.todaysDoses': "Today's doses",
  'home.ofTaken': 'of',
  'home.taken': 'Taken',
  'home.due': 'Due',
  'home.upcoming': 'Upcoming',
  'home.myMedicines': 'My medicines',
  'home.medicinesFrom': 'medicines from',
  'home.doctors': 'doctors',
  'home.addedByMe': 'Added by me',
  'home.viewAll': 'View all medicines',
  'home.ask': 'Ask SALUS',
  'home.askDescription': 'Questions about your medicines, answered from official drug labels.',
  'home.askPlaceholder': 'Can I take Glucophage with food?',
  'home.askButton': 'Ask',
  'home.loading': 'Loading your home…',
  'home.empty': 'No medicines or doses are available yet.',
  'home.error': 'We could not load your home information.',
  'home.tryAgain': 'Try again',
  'home.takenCount': 'taken',
}

export function t(key, fallback = '') {
  return english[key] ?? fallback ?? key
}
