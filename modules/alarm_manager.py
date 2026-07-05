import pygame

pygame.mixer.init()

def play_warning(sound_path):
    print("PLAYING WARNING:", sound_path)
    pygame.mixer.music.load(sound_path)
    pygame.mixer.music.play()

def play_emergency(sound_path):
    print("PLAYING EMERGENCY:", sound_path)
    pygame.mixer.music.load(sound_path)
    pygame.mixer.music.play(-1)

def stop_alarm():
    pygame.mixer.music.stop()