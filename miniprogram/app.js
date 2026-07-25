const config = require("./config");

App({
  onLaunch() {
    if (config.cloudEnvId && wx.cloud) {
      wx.cloud.init({
        env: config.cloudEnvId,
        traceUser: true
      });
    }
  },

  globalData: {
    defaultApiBaseUrl: config.apiBaseUrl,
    cloudEnvId: config.cloudEnvId,
    cloudServiceName: config.cloudServiceName,
    useCloudContainer: Boolean(config.useCloudContainer)
  }
});
