<?php
/**
 * @package     Joomla.Site
 * @subpackage  com_mipetition
 */

namespace Joomla\Component\Mipetition\Site\Controller;

\defined('_JEXEC') or die;

use Joomla\CMS\Factory;
use Joomla\CMS\MVC\Controller\FormController;
use Joomla\CMS\Language\Text;
use Joomla\CMS\Router\Route;

/**
 * Controller to handle petition submissions.
 */
class SendController extends FormController
{
    public function submit()
    {
        $app    = Factory::getApplication();
        $data   = $app->input->getArray([
            'name'       => 'string',
            'email'      => 'string',
            'address'    => 'string',
            'city'       => 'string',
            'zip'        => 'string',
            'recipient'  => 'int',
            'message'    => 'string'
        ]);

        $model = $this->getModel('Form');

        if ($model->storeSignature($data)) {
            $app->enqueueMessage(Text::_('COM_MIPETITION_THANKS'));
        } else {
            $app->enqueueMessage(Text::_('COM_MIPETITION_ERROR'), 'error');
        }

        $this->setRedirect(Route::_('index.php?option=com_mipetition', false));
    }
}
