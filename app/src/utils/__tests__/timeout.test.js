// Il limite di attesa deve liberare l'app quando una promessa non risponde,
// senza lasciare timer appesi quando la risposta arriva.
import { withTimeout } from '../timeout';

afterEach(() => {
  jest.useRealTimers();
});

describe('withTimeout', () => {
  test('lascia passare il valore quando la promessa arriva in tempo', async () => {
    jest.useFakeTimers();

    await expect(withTimeout(Promise.resolve('ok'), 5000)).resolves.toBe('ok');
    // Il timer di sicurezza e' stato spento: nessun handle appeso.
    expect(jest.getTimerCount()).toBe(0);
  });

  test('rifiuta con il motivo quando la promessa non arriva entro il limite', async () => {
    jest.useFakeTimers();
    const mai = new Promise(() => {});

    const attesa = withTimeout(mai, 1000, 'troppo lento');
    const verifica = expect(attesa).rejects.toThrow('troppo lento');
    jest.advanceTimersByTime(1000);

    await verifica;
  });

  test('propaga l errore della promessa originale', async () => {
    await expect(withTimeout(Promise.reject(new Error('rete')), 1000)).rejects.toThrow(
      'rete'
    );
  });
});
