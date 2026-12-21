const bcrypt = require('bcryptjs');
const User = require('../src/models/userModel');

const userFields = {
  email: 'hook-test@example.com',
  role: 'learner',
  profile: {
    firstName: 'Hook',
    lastName: 'Test',
    phone: '+12125550123',
  },
  address: {
    street: 'Main Street',
    city: 'New York',
    state: 'NY',
    country: 'US',
    zipCode: '10001',
  },
};

describe('User pre-save password hook', () => {
  it('hashes a modified password without needing a next callback', async () => {
    const user = new User({ ...userFields, password: 'Password123!' });

    await User.schema.s.hooks.execPre('save', user, [{}]);

    expect(user.password).not.toBe('Password123!');
    expect(await bcrypt.compare('Password123!', user.password)).toBe(true);
  });

  it('does nothing when the password was not modified', async () => {
    const existingHash = await bcrypt.hash('Password123!', 10);
    const user = User.hydrate({ ...userFields, password: existingHash });

    await User.schema.s.hooks.execPre('save', user, [{}]);

    expect(user.password).toBe(existingHash);
  });
});
