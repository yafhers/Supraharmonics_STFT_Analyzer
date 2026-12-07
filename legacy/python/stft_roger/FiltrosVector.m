% Filtro FIR pasa baja: generación para Vivado FIR Compiler

% Solicitar parámetros al usuario
fs = input('Ingrese frecuencia de muestreo (Hz): ');
fc = input('Ingrese frecuencia de corte inferior (Hz): ');
fc2 = input('Ingrese frecuencia de corte superior (Hz): ');
N = input('Ingrese número de coeficientes (taps): ');


%fs_in = 20e3; L=256; M=251; fc=9e3; N=128; % sube a 128 taps para mejor rechazo
%fs_up = fs_in * L;
%wn = fc / (fs_up/2);
%b = fir1(N-1, wn, kaiser(N, 7));  % mayor beta => mayor atenuación lateral



% Normalizar frecuencia de corte (para fir1 debe estar entre 0 y 1; 1 = Nyquist)
wn = fc / (fs/2);
wn2 = fc2 / (fs/2);
% Diseño de filtro FIR pasa baja
%b = fir1(N-1, [wn wn2]);
b = fir1(N-1, wn, "high" );
% Mostrar los coeficientes en formato para Vivado
fprintf('\nCoeficientes para pegar en Vivado (copia toda la línea):\n\n');
for i = 1:length(b)
    if i == length(b)
        fprintf('%.10f\n', b(i));
    else
        fprintf('%.10f, ', b(i));
    end
end

% (Opcional) Mostrar la respuesta en frecuencia
fvtool(b,Analysis="freq")
%fvtool(b,1);

% También puedes copiar el vector "b" al portapapeles (solo MATLAB reciente):
% clipboard('copy', num2str(b, '%.10f, ')) % ¡Ojo! Esto agrega una coma final