shader_type sky;
float h(vec2 p){return fract(sin(dot(p,vec2(89.44,311.7)))*4358.55);}
float cloud(vec2 p){
	vec2 i=floor(p),f=fract(p);
	f=f*f*(3.-2.*f);
	return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);
}
void sky(){
	vec3 v=EYEDIR;
	float t=max(v.y,0.);
	vec3 sky=mix(vec3(.96,.86,.69),vec3(.10,.48,.8),1.-exp(-4.6*t));
	vec2 p=v.xz/(t+.08)*1.15;
	float c=.57*cloud(p)+.27*cloud(p*2.2)+.16*cloud(p*5.);
	COLOR=mix(sky,vec3(1.,.96,.84),.69*smoothstep(.54,.78,c)*smoothstep(.01,.16,t));
}
