import pygame 

#button class
class Button():
	def __init__(self,x, y, image, scale):
		width = image.get_width()
		height = image.get_height()
		self.image = pygame.transform.scale(image, (int(width * scale), int(height * scale)))
		self.rect = self.image.get_rect()
		self.rect.topleft = (x, y)
		self.clicked = False

	def draw(self, surface):
		action = False

		# Get mouse state once (optimization to reduce pygame calls)
		pos = pygame.mouse.get_pos()
		mouse_pressed = pygame.mouse.get_pressed()[0]

		# Check mouseover and clicked conditions
		if self.rect.collidepoint(pos):
			if mouse_pressed == 1 and not self.clicked:
				action = True
				self.clicked = True

		if mouse_pressed == 0:
			self.clicked = False

		# Draw button
		surface.blit(self.image, (self.rect.x, self.rect.y))

		return action