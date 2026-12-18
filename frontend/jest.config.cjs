module.exports = {
  clearMocks: true,
  moduleNameMapper: {
    '\\.(css)$': '<rootDir>/jest.style-mock.cjs',
  },
  setupFilesAfterEnv: ['<rootDir>/jest.setup.cjs'],
  testEnvironment: 'jsdom',
};
