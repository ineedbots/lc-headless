"""Lap bookkeeping shared by course controllers; obstacle recovery stays with each course."""


def advance_course(bot, course):
    bot.step += 1
    if bot.step >= len(course):
        bot.step = 0
        bot.laps += 1
        bot.log(f'lap {bot.laps} complete')


def resync_course(bot, course, name, label):
    if name not in course:
        return False
    index = course.index(name)
    bot.log(f'{label}: step {bot.step} ({bot.current_name()}) -> {index} ({name})')
    bot.step = index
    return True
