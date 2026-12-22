// Fa diventare lo sprite di un colore pieno (di solito bianco) per un istante:
// si usa quando un nemico viene colpito.
shader_type canvas_item;

uniform float flash = 0.0;
uniform vec4 flash_color : source_color = vec4(1.0);

void fragment() {
	COLOR.rgb = mix(COLOR.rgb, flash_color.rgb, flash);
}
