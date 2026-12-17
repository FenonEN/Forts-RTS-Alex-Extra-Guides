if Sprites then
	for _, sprite in ipairs(Sprites) do
		if sprite.States then
			for _, state in pairs(sprite.States) do
				if state.Frames then
					for _, frame in ipairs(state.Frames) do
						if type(frame) == "table" and frame.texture then
							frame.texture = path .. "/effects/media/transparent.tga"
							frame.colour = { 1, 1, 1, 0 }
						end
					end
				end
			end
		end
	end
end
